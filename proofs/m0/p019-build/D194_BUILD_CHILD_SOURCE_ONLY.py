"""D-194 fixed medium child: source-only command/receipt supervisor.

The final admitted launcher must bind this exact file, the exact worker,
operation record and input leases. No independent invocation is permitted.
The parent owns the kill-on-close job; this module never kills unrelated processes.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time
import shutil

SOURCE_ONLY = True
WORKER_BLOB = "ccc369976c46b6238783ed4281a9228cfca9bf53"
WORK_SECONDS = 1440
WORK_BYTES = 480 * 1024 * 1024
MIN_FREE = 2 * 1024 * 1024 * 1024
MAX_LOG = 2 * 1024 * 1024
MAX_ENTRIES = 8192

def need(ok, code):
    if not ok:
        raise RuntimeError(code)

def fixed(path):
    need(path.is_absolute() and path.drive and not str(path).startswith("\\\\"), "NONLOCAL")
    for p in (path, *path.parents):
        s = p.lstat()
        need(not p.is_symlink() and not (getattr(s, "st_file_attributes", 0) & 1024),
             "REPARSE")
    return path

def walk_error(error):
    raise error

def observe(root):
    """Observed size only, not OS-enforced storage isolation."""
    total = count = 0
    for folder, dirs, files in os.walk(fixed(root), followlinks=False, onerror=walk_error):
        for name in dirs + files:
            p = fixed(Path(folder) / name)
            count += 1
            if name in files:
                total += p.stat().st_size
            need(count <= MAX_ENTRIES and total <= WORK_BYTES, "SCRATCH_CAP")
    need(shutil.disk_usage(root).free >= MIN_FREE, "FREE_SPACE")
    return total

class CommandLane:
    """Single-use fixed command sequence. Parent must supervise the entire job."""
    def __init__(self, root, dotnet, expected_restore, expected_build, start, result):
        self.root = fixed(root)
        self.dotnet = fixed(dotnet)
        self.source = fixed(root / "source")
        self.deadline = start + WORK_SECONDS
        self.result = result
        self.expected = [
            ("sdk_version", ["--version"], 30),
            ("locked_restore", list(expected_restore), 180),
            ("compile", list(expected_build), 120),
        ]
        self.index = 0
        self.failed = False
        self.result["commands"] = []
        self.result["peak_observed_bytes"] = 0

    def check(self):
        need(time.monotonic() < self.deadline, "WORK_DEADLINE")
        used = observe(self.root)
        self.result["peak_observed_bytes"] = max(used, self.result["peak_observed_bytes"])

    def run(self, label, argv, cwd, env, seconds):
        need(not SOURCE_ONLY, "SOURCE_ONLY")
        need(not self.failed and self.index < len(self.expected), "COMMAND_CONSUMED")
        want_label, want_args, want_seconds = self.expected[self.index]
        need(label == want_label and list(argv) == want_args and seconds == want_seconds
             and cwd == self.source, "COMMAND_SCOPE")
        self.index += 1
        # Once the command is reserved, any exception consumes the lane.
        self.failed = True
        self.check()
        end = min(self.deadline, time.monotonic() + seconds)
        log = self.root / (label + ".log")
        entry = {"label": label, "started": False, "exit_confirmed": False,
                 "exit_code": None, "termination_requested": False,
                 "warning_pattern_match": None, "log_sha256": None}
        self.result["commands"].append(entry)
        p = None
        try:
            with log.open("xb") as out:
                p = subprocess.Popen([str(self.dotnet), *argv], cwd=str(cwd), env=env,
                                     stdin=subprocess.DEVNULL, stdout=out,
                                     stderr=subprocess.STDOUT, shell=False)
                entry["started"] = True
                while True:
                    self.check()
                    need(time.monotonic() < end, "COMMAND_DEADLINE")
                    need(log.stat().st_size <= MAX_LOG, "COMMAND_LOG_CAP")
                    code = p.poll()
                    if code is not None:
                        entry["exit_confirmed"] = True
                        entry["exit_code"] = code
                        break
                    time.sleep(0.25)
                out.flush()
                os.fsync(out.fileno())
        finally:
            if p is not None and p.poll() is None:
                entry["termination_requested"] = True
                # Parent handles descendants and records actual job quiescence.
                try:
                    p.kill()
                    entry["exit_code"] = p.wait(timeout=3)
                    entry["exit_confirmed"] = True
                except (OSError, subprocess.TimeoutExpired):
                    entry["exit_confirmed"] = False
            if log.exists():
                size = log.stat().st_size
                entry["log_bytes"] = size
                if size <= MAX_LOG:
                    data = log.read_bytes()
                    if len(data) <= MAX_LOG:
                        entry["log_sha256"] = hashlib.sha256(data).hexdigest()
        self.check()
        need(entry["exit_confirmed"] and entry["exit_code"] == 0 and
             not entry["termination_requested"], "COMMAND_EXIT")
        need(log.stat().st_size <= MAX_LOG, "COMMAND_LOG_CAP")
        data = log.read_bytes()
        need(len(data) <= MAX_LOG, "COMMAND_LOG_CAP")
        need(hashlib.sha256(data).hexdigest() == entry["log_sha256"], "COMMAND_LOG_CHANGED")
        output = data.decode("utf-8", errors="strict")
        warning = bool(re.search(r"(?im)(\bNU\d{4}\b|\b(?:warning|error)\s*(?:[A-Z]+\d+\s*)?:)", output))
        entry["warning_pattern_match"] = warning
        need(not warning, "COMMAND_WARNING")
        self.failed = False
        return output

def save_terminal(root, result):
    """Private receipt only. Caller must pass an explicitly sanitised result.
    No raw exception, argv, local path, account, certificate identity or log content.
    A finalisation failure stays a hold; no overwrite or second receipt.
    """
    fixed(root)
    path = root / "build-child-terminal.json"
    data = json.dumps(result, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    need(0 < len(data) <= 1024 * 1024, "RECEIPT_CAP")
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    return hashlib.sha256(data).hexdigest()

def medium_tls_key_access(expected_cert_sha256, check):
    """Use the existing CurrentUser MY store, exact parent-selected public DER
    identity, no export/signing, no healing, no trust or certificate mutation.
    Caller must already verify this child's actual same-user medium token.
    A successful handle acquisition is not browser/host TLS acceptance.
    """
    need(not SOURCE_ONLY, "SOURCE_ONLY")
    need(os.name == "nt" and re.fullmatch(r"[0-9a-f]{64}", expected_cert_sha256)
         is not None, "TLS_KEY_INPUT")
    import ctypes as C
    from ctypes import wintypes as W
    class CertContext(C.Structure):
        _fields_ = [("encoding", W.DWORD), ("encoded", C.POINTER(C.c_ubyte)),
                    ("length", W.DWORD), ("info", C.c_void_p), ("store", C.c_void_p)]
    P = C.POINTER(CertContext)
    # Restrict library loads to the Windows system directory.
    crypt = C.WinDLL("crypt32.dll", use_last_error=True, winmode=0x800)
    adv = C.WinDLL("advapi32.dll", use_last_error=True, winmode=0x800)
    ncrypt = C.WinDLL("ncrypt.dll", use_last_error=True, winmode=0x800)
    def bind(lib, name, result, *args):
        f = getattr(lib, name)
        f.restype, f.argtypes = result, args
        return f
    open_store = bind(crypt, "CertOpenStore", C.c_void_p, C.c_void_p,
                      W.DWORD, C.c_void_p, W.DWORD, C.c_void_p)
    close_store = bind(crypt, "CertCloseStore", W.BOOL, C.c_void_p, W.DWORD)
    next_cert = bind(crypt, "CertEnumCertificatesInStore", P, C.c_void_p, P)
    duplicate = bind(crypt, "CertDuplicateCertificateContext", P, P)
    free_cert = bind(crypt, "CertFreeCertificateContext", W.BOOL, P)
    acquire = bind(crypt, "CryptAcquireCertificatePrivateKey", W.BOOL,
                   P, W.DWORD, C.c_void_p, C.POINTER(C.c_size_t),
                   C.POINTER(W.DWORD), C.POINTER(W.BOOL))
    release_capi = bind(adv, "CryptReleaseContext", W.BOOL, C.c_size_t, W.DWORD)
    release_cng = bind(ncrypt, "NCryptFreeObject", W.LONG, C.c_size_t)
    # SYSTEM_W, CURRENT_USER, OPEN_EXISTING, READONLY.
    name = C.create_unicode_buffer("MY")
    store = open_store(C.c_void_p(10), 0, None, 0x10000 | 0x4000 | 0x8000,
                       C.cast(name, C.c_void_p))
    need(bool(store), "TLS_STORE")
    cursor, matched = P(), P()
    handle, key_spec, caller_free = C.c_size_t(), W.DWORD(), W.BOOL()
    acquired = False
    try:
        count = 0
        while True:
            check()
            # Enumeration frees the previous context, including at end/error.
            cursor = next_cert(store, cursor)
            if not cursor:
                need((C.get_last_error() & 0xffffffff) == 0x80092004, "TLS_STORE_ENUM")
                break
            count += 1
            need(count <= 1024, "TLS_STORE_CAP")
            cert = cursor.contents
            need(bool(cert.encoded) and 0 < cert.length <= 1024 * 1024, "TLS_DER_SIZE")
            if hashlib.sha256(C.string_at(cert.encoded, cert.length)).hexdigest() == expected_cert_sha256:
                need(not matched, "TLS_CERT_DUPLICATE")
                matched = duplicate(cursor)
                need(bool(matched), "TLS_CERT_CONTEXT")
        need(bool(matched), "TLS_CERT_NOT_FOUND")
        check()
        # COMPARE_KEY, NO_HEALING, SILENT, ALLOW_NCRYPT; no cache flag.
        acquired = bool(acquire(matched, 0x4 | 0x8 | 0x40 | 0x10000, None,
                                C.byref(handle), C.byref(key_spec), C.byref(caller_free)))
        need(acquired and handle.value and key_spec.value in (1, 2, 0xffffffff),
             "TLS_KEY_ACCESS")
        # A cached/non-owned handle is not positive comparison evidence.
        need(bool(caller_free.value), "TLS_KEY_HANDLE_NOT_OWNED")
        check()
    finally:
        cleanup = True
        if acquired and handle.value and caller_free.value:
            cleanup = (release_cng(handle) == 0 if key_spec.value == 0xffffffff
                       else bool(release_capi(handle, 0))) and cleanup
        if cursor:
            cleanup = bool(free_cert(cursor)) and cleanup
        if matched:
            cleanup = bool(free_cert(matched)) and cleanup
        cleanup = bool(close_store(store, 0)) and cleanup
        need(cleanup, "TLS_CONTEXT_RELEASE")
    return True

# Deliberately no activation main, no automatic import of staged Python,
# no caller-controlled admission JSON, and no execution outside final integration.
# Final integration must establish real medium TLS key access and token, bound
# parent-derived admission/freshness, ACL/leases, exact environment and absolute
# shared monotonic start before it can supply CommandLane to execute_candidate.
if __name__ == "__main__":
    raise SystemExit("SOURCE_ONLY: no independent build child")
