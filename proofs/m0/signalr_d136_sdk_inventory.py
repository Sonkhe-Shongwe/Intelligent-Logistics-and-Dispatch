"""D-136 source-only installed SDK inventory candidate. No network, subprocess, SDK load or writes.
Direct execution intentionally disabled. Future separately approved entry must bind the operation,
source, runner and marker before calling collect; this is not a CI runner.
"""
import hashlib
import json
import os
import pathlib
import re
import stat
import time

HERE = pathlib.Path(__file__).resolve().parent
class Hold(RuntimeError):
    pass

def need(condition, reason):
    if not condition:
        raise Hold(reason)

def no_link(path):
    meta = path.lstat()
    need(not stat.S_ISLNK(meta.st_mode) and not (getattr(meta, "st_file_attributes", 0) & 0x400), "LINK_OR_REPARSE")
    return meta

def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        need(key not in out, "DUPLICATE_JSON_KEY")
        out[key] = value
    return out

def collect(dotnet_root):
    """Future entry only after separate approval. Inventory existing files, not SDK trust certification."""
    start = time.monotonic()
    contract = json.loads((HERE / "signalr_d136_compiler_contract.json").read_text(encoding="utf-8"), object_pairs_hook=unique_pairs)
    limits = contract["inventory"]
    need(os.name == "nt", "WINDOWS_ONLY")
    root = pathlib.Path(dotnet_root)
    expected = pathlib.Path(os.environ["ProgramFiles"]) / "dotnet"
    need(root.is_absolute() and root == expected and root.resolve() == root, "DOTNET_ROOT")
    for part in (root, *root.parents):
        no_link(part)
    rows, seen = [], set()
    total = 0
    def deadline():
        need(time.monotonic() - start < limits["deadline_seconds"], "INVENTORY_DEADLINE")
    def record(path):
        nonlocal total
        deadline()
        meta = no_link(path)
        need(stat.S_ISREG(meta.st_mode), "NOT_REGULAR_FILE")
        relative = path.relative_to(root).as_posix()
        need(re.fullmatch(r"[A-Za-z0-9_./+ -]{1,240}", relative) is not None, "UNREVIEWED_PATH_NAME")
        need(all(x not in ("", ".", "..") and not x.endswith((" ", ".")) for x in relative.split("/")), "PATH_SEGMENT")
        key = relative.casefold()
        need(key not in seen, "DUPLICATE_FILE")
        need(len(rows) < limits["max_files"], "FILE_COUNT_CAP")
        need(meta.st_size <= limits["max_file_bytes"] and total + meta.st_size <= limits["max_total_bytes"], "READ_CAP")
        digest = hashlib.sha256()
        count = 0
        with path.open("rb") as handle:
            while True:
                deadline()
                data = handle.read(65536)
                if not data:
                    break
                count += len(data)
                need(count <= meta.st_size, "FILE_CHANGED")
                digest.update(data)
        after = no_link(path)
        need(count == meta.st_size and after.st_size == meta.st_size and after.st_mtime_ns == meta.st_mtime_ns and after.st_ino == meta.st_ino, "FILE_CHANGED")
        seen.add(key)
        total += count
        rows.append({"relative_path":relative,"bytes":count,"sha256":digest.hexdigest()})
    record(root / "dotnet.exe")
    for name in limits["roots"]:
        directory = root / name
        need(directory.is_dir() and directory.resolve() == directory, "INVENTORY_ROOT_MISSING")
        for part in directory.parents:
            no_link(part)
        no_link(directory)
        def walk(folder):
            deadline()
            for child in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
                deadline()
                meta = no_link(child)
                if stat.S_ISDIR(meta.st_mode):
                    walk(child)
                elif stat.S_ISREG(meta.st_mode):
                    record(child)
                else:
                    raise Hold("UNEXPECTED_FILE_TYPE")
        walk(directory)
    rows.sort(key=lambda row: row["relative_path"].casefold())
    actual = {row["relative_path"].casefold() for row in rows}
    need(all(path.casefold() in actual for path in limits["required"]), "REQUIRED_FILE_MISSING")
    result = {"status":"INVENTORY_REVIEW_REQUIRED","sdk_candidate":contract["sdk"],"reference_pack_candidate":contract["runtime"],
              "files":rows,"count":len(rows),"total_bytes":total,"elapsed_seconds":round(time.monotonic()-start,6),
              "network":False,"sdk_execution":False,"temporary_writes":False,"compiler_input_acceptance":False}
    encoded = json.dumps(result, ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    need(len(encoded) <= limits["max_receipt_bytes"], "RECEIPT_CAP")
    return result

if __name__ == "__main__":
    raise SystemExit("D-136 SOURCE ONLY: separate exact execution approval and reviewed entry required.")
