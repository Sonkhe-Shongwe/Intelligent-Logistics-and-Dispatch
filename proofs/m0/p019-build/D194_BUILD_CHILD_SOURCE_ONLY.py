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
WORKER_BLOB = "f83846392873effc893604ac2e3e1982fb729f75"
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

# Deliberately no activation main, no automatic import of staged Python,
# no caller-controlled admission JSON, and no execution outside final integration.
# Final integration must establish real medium TLS key access and token, bound
# parent-derived admission/freshness, ACL/leases, exact environment and absolute
# shared monotonic start before it can supply CommandLane to execute_candidate.
if __name__ == "__main__":
    raise SystemExit("SOURCE_ONLY: no independent build child")
