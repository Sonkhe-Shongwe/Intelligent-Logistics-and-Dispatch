"""D-136 inert normalized compiler-input verification scaffold, not an executable runner.
No file IO, process launch, evaluation, compilation or network. Unpopulated reviewed pins fail closed.
The future capture controller must hash actual files, classify canonical absolute paths with no
links/reparse points, compare actual target/task/import provenance, and parse actual Csc args.
"""
import re

class Hold(RuntimeError):
    pass

def require(condition, reason):
    if not condition:
        raise Hold(reason)

def index(rows, label):
    require(isinstance(rows, list) and 0 <= len(rows) <= 12000, label+"_SHAPE")
    result = {}
    for row in rows:
        require(isinstance(row, dict) and set(row) == {"family","relative_path","bytes","sha256"}, label+"_ROW")
        family, path = row["family"], row["relative_path"]
        require(family in ("package","sdk","framework","fixture"), label+"_FAMILY")
        require(isinstance(path,str) and re.fullmatch(r"[A-Za-z0-9_./+ -]{1,240}",path) is not None, label+"_PATH")
        require(all(p not in ("",".","..") and not p.endswith((" ",".")) for p in path.split("/")), label+"_PATH")
        require(type(row["bytes"]) is int and 0 <= row["bytes"] <= 268435456, label+"_SIZE")
        require(isinstance(row["sha256"],str) and re.fullmatch(r"[0-9a-f]{64}",row["sha256"]) is not None, label+"_HASH")
        key = (family, path.casefold())
        require(key not in result, label+"_DUPLICATE")
        result[key] = (row["bytes"],row["sha256"])
    return result

def review(contract, actual):
    # This scaffold cannot award credit: exact independently reviewed closure and
    # expected selection must be populated in a later approved source revision.
    require(contract.get("execution_authorised") is True, "EXECUTION_NOT_AUTHORISED")
    capture = contract["capture"]
    require(isinstance(contract["inventory"].get("installed_manifest"),list) and contract["inventory"]["installed_manifest"], "INSTALLED_MANIFEST_UNREVIEWED")
    for key in ("expected_reference_set","expected_analyzer_set","expected_import_set","expected_task_set","expected_source_set","expected_other_input_set"):
        require(isinstance(capture.get(key),list), "EXPECTED_SET_UNREVIEWED")
    require(actual.get("skip_compiler_execution") is True and actual.get("provide_command_line_args") is True, "CSC_MODE")
    require(actual.get("host_compiler") is False and actual.get("shared_compilation") is False, "HOST_COMPILER_MODE")
    require(actual.get("compiler_launch") is False and actual.get("output_assemblies") == [], "UNEXPECTED_COMPILATION")
    require(actual.get("unclassified_arguments") == [] and actual.get("unclassified_inputs") == [], "UNCLASSIFIED_INPUT")
    require(actual.get("package_imports") == [] and actual.get("package_analyzers") == [], "PACKAGE_EXECUTABLE_INPUT")
    expected_pkg = {("package",p["relative_path"].casefold()):(p["bytes"],p["sha256"]) for p in contract["package_reference_candidates"]}
    observed = {}
    for kind in ("reference","analyzer","import","task","source","other_input"):
        expected = index(capture["expected_"+kind+"_set"],kind.upper()+"_EXPECTED")
        got = index(actual.get(kind+"_set"),kind.upper()+"_OBSERVED")
        require(got == expected, kind.upper()+"_SET_MISMATCH")
        if kind != "reference":
            require(not any(k[0]=="package" for k in got), kind.upper()+"_PACKAGE")
        else:
            require(all(expected_pkg.get(k)==v for k,v in got.items() if k[0]=="package"), "PACKAGE_REFERENCE_PIN")
        observed[kind] = got
    require(observed["reference"], "EMPTY_REFERENCES")
    require(observed["source"], "EMPTY_SOURCES")
    require(index(actual.get("csc_reference_set"),"CSC_REFERENCES")==observed["reference"], "CSC_REFERENCE_MISMATCH")
    require(index(actual.get("csc_analyzer_set"),"CSC_ANALYZERS")==observed["analyzer"], "CSC_ANALYZER_MISMATCH")
    require(index(actual.get("csc_source_set"),"CSC_SOURCES")==observed["source"], "CSC_SOURCE_MISMATCH")
    return {"status":"NORMALIZED_INPUTS_MATCH_REVIEW_REQUIRED","compiler_launched":False,"acceptance_credit":0}

if __name__ == "__main__":
    raise SystemExit("D-136 SOURCE ONLY: no executable proof entry.")
