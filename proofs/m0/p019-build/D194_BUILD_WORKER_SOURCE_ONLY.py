"""D-194/D-195 source-only restore/build worker candidate.

Not an executable handoff. The final fixed medium-integrity supervisor must
bind actual platform, source, TLS, audit, privilege, XML and operation evidence,
hold input leases, supervise its owned job and enforce the total budgets.
No independent launch, network acquisition, host execution, cleanup or retry.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

SOURCE_ONLY = True
MANIFEST_BLOB = "a9668e1cdcd8e4b765cce6da930641b867853e9a"
SDK = "10.0.404"
RUNTIME = "10.0.15"
REPOSITORY_SIGNERS = ["0E5F38F57DC1BCC806D8494F4F90FBCEDD988B46760709CBEEC6F4219AA6157D","5A2901D6ADA3D18260B9C6DFE2133C95D74B9EEF6AE0E5DC334C8454D1477DF4","1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D"]
TARGETS = {"net10.0", "net10.0/win-x64"}
WORK_BYTES = 480 * 1024 * 1024
PINNED_IMPORTS = ["microsoft.entityframeworkcore/10.0.15/buildTransitive/net10.0/Microsoft.EntityFrameworkCore.props","sqlite/3.54.1/buildTransitive/net9.0/SQLite.targets"]
PINNED_NATIVE = "922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f"
BUILD_SUFFIX = (".props", ".targets", ".tasks", ".proj", ".ps1", ".cmd",
                ".bat", ".sh", ".csx", ".fsx")
EXEC_SUFFIX = (".dll", ".exe", ".so", ".dylib", ".ps1", ".cmd",
               ".bat", ".sh", ".csx", ".fsx")
BUILD_ROOTS = {"analyzers", "tools", "build", "buildtransitive",
               "buildmultitargeting", "contentfiles"}

def need(ok, code):
    if not ok:
        raise RuntimeError(code)

def no_link(path):
    # No path normalization through a reparse point or symlink.
    for p in (path, *path.parents):
        info = p.lstat()
        need(not p.is_symlink() and not (getattr(info, "st_file_attributes", 0) & 1024),
             "UNEXPECTED_REPARSE")
    return path

def read_bounded(path, cap):
    no_link(path)
    need(path.is_file() and 0 < path.stat().st_size <= cap, "INPUT_SIZE")
    data = path.read_bytes()
    need(0 < len(data) <= cap, "INPUT_READ_SIZE")
    return data

def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def digest(path, algorithm="sha256", check=lambda: None):
    no_link(path)
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            check()
            h.update(block)
    return h.hexdigest() if algorithm == "sha256" else base64.b64encode(h.digest()).decode("ascii")

def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        need(key not in out, "JSON_DUPLICATE")
        out[key] = value
    return out

def json_data(data):
    return json.loads(data.decode("utf-8-sig", errors="strict"), object_pairs_hook=unique_pairs)

def read_json(path, cap=4 * 1024 * 1024):
    return json_data(read_bounded(path, cap))

def parse_xml(data):
    text = data.decode("utf-8-sig", errors="strict")
    need("<!DOCTYPE" not in text.upper() and "<!ENTITY" not in text.upper(), "XML_DTD")
    return ET.fromstring(text)

def tag(node):
    return node.tag.rsplit("}", 1)[-1]

def package_rows(pins):
    rows = {p["id"] + "/" + p["version"]: p for p in pins["packages"]}
    need(len(rows) == len(pins["packages"]) == 13, "PACKAGE_COUNT")
    for key, p in rows.items():
        need(re.fullmatch(r"[a-z0-9._-]+/[0-9.]+", key) is not None, "PACKAGE_ID")
        need(all(re.fullmatch(r"[A-Za-z0-9+/]{86}==", p[k]) for k in
                 ("raw_sha512", "content_sha512")), "PACKAGE_HASH_FORMAT")
    return rows

def load_pins(path):
    raw = read_bounded(path, 65536)
    need(git_blob(raw) == MANIFEST_BLOB, "MANIFEST_BLOB")
    pins = json_data(raw)
    need(pins["sdk"] == SDK and pins["runtime"] == RUNTIME and
         pins["framework"] == "net10.0" and pins["rid"] == "win-x64" and
         pins["expected_imports"] == PINNED_IMPORTS and
         pins["native"]["sha256"] == PINNED_NATIVE, "MANIFEST_SCOPE")
    need(not any(pins[k] for k in ("execution_enabled", "restore_enabled",
                                   "build_enabled", "host_enabled")), "FROZEN_MANIFEST_FLAGS")
    package_rows(pins)
    return pins

def validate_source(source, pins, check):
    expected = {}
    for row in pins["source_files"]:
        check()
        prefix = "proofs/m0/p019/"
        need(row["path"].startswith(prefix), "SOURCE_PREFIX")
        rel = row["path"][len(prefix):]
        need(re.fullmatch(r"[A-Za-z0-9._/-]+", rel) is not None and
             all(part not in ("", ".", "..") for part in rel.split("/")), "SOURCE_PATH")
        need(rel not in expected, "SOURCE_DUPLICATE")
        data = read_bounded(source / rel, 65536)
        need(len(data) == row["bytes"] and git_blob(data) == row["blob"], "SOURCE_BLOB")
        expected[rel] = row["blob"]
    need(len(expected) == 17, "SOURCE_COUNT")
    return expected

def checked_zip_inventory(archive, check, cap):
    inventory = archive.infolist()
    need(len(inventory) <= cap, "ZIP_COUNT")
    # Python 3.12.3 has an unbounded BZIP2/LZMA decompression issue.
    # Reject every unsupported method before opening any member.
    for info in inventory:
        check()
        need(info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
             "ZIP_COMPRESSION_METHOD")
        need(not (info.flag_bits & 0x1), "ZIP_ENCRYPTED")
    return inventory


def verify_feed(feed, pins, check):
    rows = package_rows(pins)
    need({p.name for p in no_link(feed).iterdir()} ==
         {key.replace("/", ".") + ".nupkg" for key in rows}, "FEED_SET")
    docs, executable_assets, entries, expanded = {}, set(), 0, 0
    for key, pin in rows.items():
        check()
        archive = no_link(feed / (key.replace("/", ".") + ".nupkg"))
        need(archive.is_file() and archive.stat().st_size == pin["bytes"] and
             digest(archive, "sha512", check) == pin["raw_sha512"], "FEED_RAW_HASH")
        with zipfile.ZipFile(archive) as z:
            seen = set()
            inventory = checked_zip_inventory(z, check, pins["limits"]["entry_max_per_archive"])
            for info in inventory:
                check()
                name = info.filename
                low = name.lower()
                parts = name.rstrip("/").split("/")
                need(name and "\\" not in name and ":" not in name and
                     all(p not in ("", ".", "..") for p in parts) and low not in seen,
                     "ZIP_PATH")
                seen.add(low)
                entries += 1
                expanded += info.file_size
                need(entries <= pins["limits"]["entry_max_total"] and
                     expanded <= pins["limits"]["uncompressed_max"] and
                     info.file_size <= pins["limits"]["entry_bytes_max"], "ZIP_BUDGET")
                if info.is_dir():
                    continue
                if low.endswith(BUILD_SUFFIX):
                    need(info.file_size <= 65536, "BUILD_XML_SIZE")
                    data = z.read(info)
                    path = key + "/" + name
                    need(path in pins["reviewed_build_documents"] and
                         hashlib.sha256(data).hexdigest() == pins["reviewed_build_documents"][path],
                         "BUILD_XML_HASH")
                    doc = parse_xml(data)
                    need(tag(doc) == "Project" and not any(tag(n) in {"UsingTask", "Exec", "Import"}
                         for n in doc.iter()), "BUILD_XML_UNEXPECTED_TASK")
                    docs[path] = hashlib.sha256(data).hexdigest()
                if parts[0].lower() in BUILD_ROOTS and low.endswith(EXEC_SUFFIX):
                    executable_assets.add(key + "/" + name)
            if key == pins["native"]["package"]:
                native = z.getinfo(pins["native"]["entry"])
                h = hashlib.sha256()
                with z.open(native) as stream:
                    for block in iter(lambda: stream.read(65536), b""):
                        check()
                        h.update(block)
                need(h.hexdigest() == PINNED_NATIVE, "NATIVE_ARCHIVE")
    need(docs == pins["reviewed_build_documents"] and
         executable_assets == {pins["excluded_analyzer"]}, "BUILD_ASSET_SET")
    # This structural XML check is not the unresolved original byte/semantic review.
    return {"packages": len(rows), "documents": len(docs), "entries": entries,
            "declared_bytes": expanded, "native_hash": PINNED_NATIVE}

def validate_gate(pins, admission, audit):
    # The future supervisor must create these facts from actual evidence and
    # bind them to the one-use operation, not accept owner-provided booleans.
    required = ("platform_admitted", "medium_token_verified", "medium_tls_key_access",
                "source_staged", "feed_staged", "build_xml_semantics_reviewed",
                "input_leases_held", "operation_reserved")
    need(all(admission.get(k) is True for k in required), "ADMISSION_HOLD")
    need(audit.get("gate") is True and audit.get("advisories") == [] and
         type(audit.get("requests")) is int and 3 <= audit["requests"] <= 18 and
         len(audit.get("pages", [])) == audit["requests"], "AUDIT_GATE")
    need(type(audit.get("body_bytes")) is int and 0 < audit["body_bytes"] <= 64 * 1024 * 1024,
         "AUDIT_BYTES")
    records = audit.get("packages", [])
    keys = [p["id"] + "/" + p["version"] for p in records
            if p.get("advisory") == "NO_MATCH_IN_RETRIEVED_FEED"]
    need(len(records) == len(keys) == 13 and set(keys) == set(package_rows(pins)), "AUDIT_PIN_SET")
    # Freshness and exact receipt identity remain parent-supervised prerequisites.

def local_config(feed):
    doc = ET.Element("configuration")
    ET.SubElement(ET.SubElement(doc, "config"), "add",
                  key="signatureValidationMode", value="require")
    sources = ET.SubElement(doc, "packageSources")
    ET.SubElement(sources, "clear")
    ET.SubElement(sources, "add", key="verified-local", value=str(feed))
    ET.SubElement(ET.SubElement(doc, "auditSources"), "clear")
    ET.SubElement(ET.SubElement(doc, "fallbackPackageFolders"), "clear")
    mapping = ET.SubElement(doc, "packageSourceMapping")
    ET.SubElement(ET.SubElement(mapping, "packageSource", key="verified-local"), "package", pattern="*")
    signers = ET.SubElement(doc, "trustedSigners")
    ET.SubElement(signers, "clear")
    repo = ET.SubElement(signers, "repository", name="nuget.org",
                         serviceIndex="https://api.nuget.org/v3/index.json")
    for fp in REPOSITORY_SIGNERS:
        ET.SubElement(repo, "certificate", fingerprint=fp, hashAlgorithm="SHA256",
                      allowUntrustedRoot="false")
    return ET.tostring(doc, encoding="utf-8", xml_declaration=True)

def write_new(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

def clean_env(root, dotnet):
    # Fixed admitted OS paths only; do not inherit PATH, proxies, MSBuild,
    # NuGet or Python environment overrides. Caller creates private directories.
    system = Path(os.environ["SystemRoot"])
    env = {"SystemRoot": str(system), "WINDIR": str(system),
           "PATH": str(dotnet.parent) + os.pathsep + str(system / "System32"),
           "SystemDrive": system.drive, "COMSPEC": str(system / "System32" / "cmd.exe"),
           "PATHEXT": ".COM;.EXE;.BAT;.CMD", "DOTNET_ROOT": str(dotnet.parent),
           "DOTNET_MULTILEVEL_LOOKUP": "0", "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
           "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
           "DOTNET_CLI_UI_LANGUAGE": "en-US", "DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE": "true",
           "MSBUILDDISABLENODEREUSE": "1", "NUGET_CERT_REVOCATION_MODE": "online"}
    for key, name in {"DOTNET_CLI_HOME":"cli", "USERPROFILE":"home", "HOME":"home",
                      "APPDATA":"appdata", "LOCALAPPDATA":"localappdata", "TEMP":"temp",
                      "TMP":"temp", "NUGET_PACKAGES":"packages", "NUGET_HTTP_CACHE_PATH":"http",
                      "NUGET_PLUGINS_CACHE_PATH":"plugins", "NUGET_SCRATCH":"scratch"}.items():
        env[key] = str(no_link(root / name))
    return env

def command_plan(source, root):
    # Fixed argv, no shell, no host/test/publish execution.
    proj = str(source / "RecoveryProof.csproj")
    common = ["-p:ImportDirectoryBuildProps=false", "-p:ImportDirectoryBuildTargets=false",
              "-p:RestoreAdditionalProjectSources=", "-p:RestoreFallbackFolders=",
              "-p:RestoreAdditionalProjectFallbackFolders=", "-p:RestoreIgnoreFailedSources=false",
              "-p:TreatWarningsAsErrors=true", "-p:UseSharedCompilation=false"]
    restore = ["restore", proj, "--configfile", str(root / "NuGet.Config"),
               "--packages", str(root / "packages"), "--locked-mode", "--no-http-cache",
               "--disable-parallel", "--disable-build-servers", "--verbosity", "normal",
               "-p:ImportProjectExtensionProps=false", "-p:ImportProjectExtensionTargets=false",
               "-p:NuGetAudit=false"] + common
    build = ["build", proj, "--no-restore", "--disable-build-servers", "-c", "Release",
             "--verbosity", "normal", "-m:1"] + common
    return restore, build

def check_imports(source, cache, pins, check):
    imported = []
    for suffix in ("props", "targets"):
        doc = parse_xml(read_bounded(source / "obj" / ("RecoveryProof.csproj.nuget.g." + suffix), 128 * 1024))
        for node in doc.iter():
            check()
            kind = tag(node)
            need(kind not in {"UsingTask", "Target", "Exec", "Choose"}, "GENERATED_BUILD_LOGIC")
            if kind != "Import":
                continue
            value = node.attrib.get("Project", "").replace("\\", "/")
            prefix = "$(NuGetPackageRoot)"
            need(value.startswith(prefix), "IMPORT_ROOT")
            rel = value[len(prefix):].lstrip("/")
            need(rel in pins["expected_imports"] and rel not in imported, "UNEXPECTED_IMPORT")
            need(digest(cache / rel, check=check) == pins["reviewed_build_documents"][rel], "IMPORT_HASH")
            imported.append(rel)
    need(sorted(imported) == sorted(PINNED_IMPORTS), "IMPORT_COVERAGE")
    return imported

# D-194: compare actual extracted package bytes to the admitted local archives.
ASSET_GROUPS = {"compile", "runtime", "native", "resource", "runtimeTargets",
                "build", "buildMultiTargeting", "buildTransitive", "contentFiles", "analyzers"}
ASSET_METADATA = {"type", "dependencies", "frameworkAssemblies", "frameworkReferences"}

def asset_path(value):
    need(isinstance(value, str) and 0 < len(value) <= 1024 and
         "\\" not in value and ":" not in value and "\0" not in value, "ASSET_PATH")
    parts = value.split("/")
    need(all(p and p not in (".", "..") and p == p.rstrip(" .") and
             not any(ord(c) < 32 or c in '<>"|?*' for c in p) and
             not re.fullmatch(r"(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])", p.split(".")[0])
             for p in parts), "ASSET_PATH")
    return value.lower()

def asset_walk_error(error):
    raise error

def validate_extracted_assets(cache, feed, assets, pins, check):
    rows = package_rows(pins)
    selected = {key: set() for key in rows}
    libraries = assets["libraries"]
    need(len(libraries) == 13, "ASSET_LIBRARY_COUNT")
    for name, library in libraries.items():
        key = name.lower()
        need(key in rows and library["type"] == "package" and
             library["path"].lower() == key and library["sha512"] == rows[key]["content_sha512"],
             "ASSET_LIBRARY_IDENTITY")
    for target in assets["targets"].values():
        need(len(target) == 13, "ASSET_TARGET_COUNT")
        for name, groups in target.items():
            key = name.lower()
            need(key in rows and set(groups) <= ASSET_GROUPS | ASSET_METADATA,
                 "ASSET_UNREVIEWED_GROUP")
            for group in ASSET_GROUPS & set(groups):
                need(isinstance(groups[group], dict), "ASSET_GROUP_SHAPE")
                for name in groups[group]:
                    rel = asset_path(name)
                    if group.startswith("build"):
                        need(key + "/" + rel in {x.lower() for x in pins["expected_imports"]}
                             or rel.endswith("/_._"), "ASSET_BUILD_SELECTION")
                    if group == "analyzers":
                        need(key + "/" + rel == pins["excluded_analyzer"].lower(),
                             "ASSET_ANALYZER_SELECTION")
                    selected[key].add(rel)
    total = files = selected_count = 0
    evidence = []
    for key, pin in sorted(rows.items()):
        check()
        base = no_link(cache / key)
        name = key.replace("/", ".") + ".nupkg"
        archive = no_link(feed / name)
        need(archive.stat().st_size == pin["bytes"] and
             digest(archive, "sha512", check) == pin["raw_sha512"], "ASSET_ARCHIVE_HASH")
        generated = {name, name + ".sha512", ".nupkg.metadata"}
        observed = set()
        package_files = package_bytes = 0
        with zipfile.ZipFile(archive) as z:
            inventory = {}
            for info in checked_zip_inventory(z, check, pins["limits"]["entry_max_per_archive"]):
                check()
                if info.is_dir():
                    continue
                rel = asset_path(info.filename)
                need(rel not in inventory and rel not in generated, "ASSET_ARCHIVE_ALIAS")
                inventory[rel] = info
            need(len(inventory) <= pins["limits"]["entry_max_per_archive"], "ASSET_ARCHIVE_COUNT")
            for folder, dirs, names in os.walk(base, followlinks=False, onerror=asset_walk_error):
                for directory in dirs:
                    no_link(Path(folder) / directory)
                for filename in names:
                    check()
                    path = no_link(Path(folder) / filename)
                    rel = asset_path(path.relative_to(base).as_posix())
                    need(rel not in observed and path.is_file(), "ASSET_CACHE_ALIAS")
                    observed.add(rel)
                    if rel in generated:
                        continue  # checked by the raw archive/sidecar/metadata gate
                    need(rel in inventory, "ASSET_UNEXPECTED_EXTRACTED_FILE")
                    info = inventory[rel]
                    size = path.stat().st_size
                    need(size == info.file_size and size <= pins["limits"]["entry_bytes_max"],
                         "ASSET_EXTRACTED_SIZE")
                    total += size
                    files += 1
                    need(total <= pins["limits"]["uncompressed_max"] and
                         files <= pins["limits"]["entry_max_total"], "ASSET_COMPARE_CAP")
                    with z.open(info) as expected, path.open("rb") as actual:
                        compared = 0
                        while True:
                            check()
                            a, b = expected.read(65536), actual.read(65536)
                            need(a == b, "ASSET_EXTRACTED_BYTES")
                            if not a:
                                break
                            compared += len(a)
                        need(compared == size, "ASSET_COMPARE_SIZE")
                    package_files += 1
                    package_bytes += size
        need(generated <= observed and selected[key] <= observed - generated, "ASSET_SELECTED_MISSING")
        selected_count += len(selected[key])
        evidence.append({"id": key, "files": package_files, "bytes": package_bytes,
                         "selected_paths": len(selected[key])})
    return {"packages": evidence, "files": files, "bytes": total,
            "selected_paths": selected_count, "gate": True}

def validate_restore(source, root, pins, check):
    # Compare exact frozen lock bytes (not a re-created dependency graph).
    lock = read_bounded(source / "packages.lock.json", 65536)
    need(git_blob(lock) == pins["lock_blob"], "LOCK_CHANGED")
    rows = package_rows(pins)
    graph = json_data(lock)["dependencies"]
    seen = {}
    for target, deps in graph.items():
        need(target in TARGETS, "LOCK_TARGET")
        for name, info in deps.items():
            key = name.lower() + "/" + info["resolved"]
            need(key in rows and info["contentHash"] == rows[key]["content_sha512"], "LOCK_CONTENT")
            seen[key] = info["contentHash"]
    need(set(seen) == set(rows), "LOCK_SET")
    assets = read_json(source / "obj" / "project.assets.json")
    need(set(assets["targets"]) == TARGETS, "ASSET_TARGETS")
    for target in assets["targets"].values():
        need({name.lower() for name, value in target.items() if value["type"] == "package"} ==
             set(rows) and all(value["type"] == "package" for value in target.values()), "ASSET_GRAPH")
    need({name.lower() for name in assets["libraries"]} == set(rows), "LIBRARY_SET")
    cache = no_link(root / "packages")
    folders = assets.get("packageFolders", {})
    need(len(folders) == 1 and os.path.normcase(os.path.normpath(next(iter(folders)))) ==
         os.path.normcase(os.path.normpath(str(cache))), "ASSET_CACHE_ROOT")
    feed = no_link(root / "feed")
    found = set()
    for name_dir in cache.iterdir():
        check()
        need(no_link(name_dir).is_dir(), "CACHE_DIR")
        for ver_dir in name_dir.iterdir():
            key = name_dir.name + "/" + ver_dir.name
            need(no_link(ver_dir).is_dir() and key in rows and key not in found, "CACHE_SET")
            p = rows[key]
            archive = ver_dir / (p["id"] + "." + p["version"] + ".nupkg")
            sidecar = archive.with_name(archive.name + ".sha512")
            need(digest(archive, "sha512", check) == p["raw_sha512"] and
                 read_bounded(sidecar, 256).decode("utf-8-sig").strip() == p["raw_sha512"], "CACHE_RAW_HASH")
            meta = read_json(ver_dir / ".nupkg.metadata", 65536)
            need(meta.get("contentHash") == p["content_sha512"] and
                 os.path.normcase(os.path.normpath(meta.get("source", ""))) ==
                 os.path.normcase(os.path.normpath(str(feed))), "CACHE_SIGNED_CONTENT_SOURCE")
            found.add(key)
    need(found == set(rows), "CACHE_COVERAGE")
    extracted = validate_extracted_assets(cache, feed, assets, pins, check)
    imports = check_imports(source, cache, pins, check)
    native = cache / pins["native"]["package"] / pins["native"]["entry"]
    need(digest(native, check=check) == PINNED_NATIVE, "RESTORED_NATIVE_HASH")
    return {"packages": len(found), "targets": sorted(TARGETS), "imports": imports,
            "native_sha256": PINNED_NATIVE, "extracted_assets": extracted}

def verify_output(source, check):
    out = no_link(source / "bin" / "Release" / "net10.0" / "win-x64")
    for required in ("RecoveryProof.dll", "RecoveryProof.deps.json",
                     "RecoveryProof.runtimeconfig.json", "e_sqlite3.dll"):
        need(no_link(out / required).is_file(), "BUILD_OUTPUT")
    need(digest(out / "e_sqlite3.dll", check=check) == PINNED_NATIVE, "OUTPUT_NATIVE")
    entries, total = [], 0
    for folder, dirs, files in os.walk(out, followlinks=False, onerror=asset_walk_error):
        for d in dirs:
            no_link(Path(folder) / d)
        for name in files:
            check()
            p = no_link(Path(folder) / name)
            size = p.stat().st_size
            total += size
            need(total <= WORK_BYTES and len(entries) < 8192, "OUTPUT_CAP")
            entries.append({"path": p.relative_to(out).as_posix(), "bytes": size,
                            "sha256": digest(p, check=check)})
    return {"files": sorted(entries, key=lambda x: x["path"]), "bytes": total,
            "native_sha256": PINNED_NATIVE, "host_started": False}

def execute_candidate(root, dotnet, pins, admission, audit, check, run, result):
    # The eventual run callback must be the fixed, reviewed medium worker's
    # job-supervised process interface with deadline/log/storage checks.
    # No executable operation can enter this source-only candidate.
    need(not SOURCE_ONLY, "SOURCE_ONLY")
    validate_gate(pins, admission, audit)
    source = root / "source"
    feed = root / "feed"
    expected = validate_source(source, pins, check)
    result["feed"] = verify_feed(feed, pins, check)
    # No directory-build override or stale obj/bin allowed before restore.
    need({p.name for p in source.iterdir()} ==
         {x.split("/")[0] for x in expected}, "PROJECT_ROOT_SET")
    write_new(root / "NuGet.Config", local_config(feed))
    write_new(source / "global.json", json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}).encode("utf-8"))
    env = clean_env(root, dotnet)
    restore, build = command_plan(source, root)
    need(run("sdk_version", ["--version"], source, env, 30).strip() == SDK, "SDK_VERSION")
    # Restore override is the sole D-195 duplicate audit exception.
    run("locked_restore", restore, source, env, 180)
    result["restore"] = validate_restore(source, root, pins, check)
    validate_source(source, pins, check)
    run("compile", build, source, env, 120)
    result["output"] = verify_output(source, check)
    result["status"] = "REVIEW_REQUIRED"

if __name__ == "__main__":
    raise SystemExit("SOURCE_ONLY: no independent restore or build")
