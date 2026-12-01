"""Pure offline workflow renderer. No execution, network, Git writes or activation."""
import hashlib
import json
import pathlib
import re
import sys

ROOT=pathlib.Path(__file__).resolve().parents[1]
TEMPLATE=ROOT/"qa/workspace/templates/workspace-offline-v1.yml.txt"
MODE="workspace-offline-v1"
AUTHORITY="D-159 reviewed bounded offline workspace regression; explicit per-operation authorisation required"
SCOPE="One standard public hosted Windows x64 job, max10min/5min offline tests; fixed suite, disposable Git fixtures and mocks; no live provider, browser or owner-device execution"
SENTINEL="LAP_WORKSPACE_FIXED_OFFLINE_PASS"

def require(ok,code):
    if not ok:raise ValueError(code)

def oid(s):
    require(isinstance(s,str) and re.fullmatch(r"[0-9a-f]{40}",s),"CI_OID")
    return s

def encoded(obj):
    return (json.dumps(obj,indent=2,ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()

def load_json(data):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            require(k not in obj,"CI_DUPLICATE_KEY")
            obj[k]=v
        return obj
    return json.loads(data,object_pairs_hook=unique,parse_constant=lambda s: (_ for _ in ()).throw(ValueError("CI_NONFINITE")))

def render(spec):
    require(type(spec) is dict and set(spec)=={"slug","source_sha","source_tree","source_pins"},"CI_SPEC_SHAPE")
    slug=spec["slug"]
    require(isinstance(slug,str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug) and 8<=len(slug)<=48,"CI_SLUG")
    source=oid(spec["source_sha"]);tree=oid(spec["source_tree"]);pins=spec["source_pins"]
    require(type(pins) is dict and 1<=len(pins)<=5000,"CI_PIN_COUNT")
    for p,h in pins.items():
        require(isinstance(p,str) and len(p)<=240 and re.fullmatch(r"[A-Za-z0-9_. /-]+",p) and all(x not in ("",".","..") for x in p.split("/")) and not p.lower().startswith((".git/",".github/workflows/")),"CI_PIN_PATH")
        oid(h)
    require(len({p.lower() for p in pins})==len(pins),"CI_CASE_COLLISION")
    branch="qa/workspace-"+slug
    operation="LAP-WORKSPACE-OFFLINE-"+slug.upper()
    marker_path="qa/workspace/APPROVAL_"+slug.upper().replace("-","_")+".json"
    workflow_path=".github/workflows/workspace-"+slug+"-once.yml"
    marker=encoded({"operation_id":operation,"authority":AUTHORITY,"branch":branch,"source_sha":source,"source_tree":tree,"mode":MODE,"source_pins":dict(sorted(pins.items())),"scope":SCOPE})
    values={"BRANCH":branch,"MARKER_PATH":marker_path,"WORKFLOW_PATH":workflow_path,"SOURCE_SHA":source,"SOURCE_TREE":tree,"MARKER_BLOB":blob(marker),"OPERATION_ID":operation,"PIN_COUNT":str(len(pins))}
    template=TEMPLATE.read_text(encoding="utf-8")
    require(set(re.findall(r"@@([A-Z_]+)@@",template))==set(values),"CI_TEMPLATE_SLOTS")
    workflow=re.sub(r"@@([A-Z_]+)@@",lambda m:values[m[1]],template).encode("ascii")
    require(b"@@" not in workflow,"CI_TEMPLATE_UNRESOLVED")
    return {"branch":branch,"operation_id":operation,"marker_path":marker_path,"workflow_path":workflow_path,"marker":marker,"workflow":workflow}

def verify(root,marker_path,workflow_path):
    # The CLI accepts only the fixed derived activation paths. No write.
    require(re.fullmatch(r"qa/workspace/APPROVAL_[A-Z0-9_]+\.json",marker_path) and re.fullmatch(r"\.github/workflows/workspace-[a-z0-9-]+-once\.yml",workflow_path),"CI_VERIFY_PATH")
    raw=(root/marker_path).read_bytes()
    require(len(raw)<=1024*1024,"CI_MARKER_CAP")
    marker=load_json(raw)
    slug=workflow_path[len(".github/workflows/workspace-"):-len("-once.yml")]
    result=render({"slug":slug,"source_sha":marker["source_sha"],"source_tree":marker["source_tree"],"source_pins":marker["source_pins"]})
    require(marker_path==result["marker_path"] and workflow_path==result["workflow_path"],"CI_PATH_BINDING")
    require(raw==result["marker"] and (root/workflow_path).read_bytes()==result["workflow"],"CI_ACTIVATION_MISMATCH")
    print("WORKSPACE_CI_RENDERER_MATCH")

def main():
    args=sys.argv[1:]
    if len(args)==4 and args[0]=="verify":
        verify(pathlib.Path(args[1]),args[2],args[3]);return
    if len(args)==2 and args[0]=="render":
        data=pathlib.Path(args[1]).read_bytes()
        require(len(data)<=1024*1024,"CI_SPEC_CAP")
        r=render(load_json(data))
        print(json.dumps({**r,"marker":r["marker"].decode("ascii"),"workflow":r["workflow"].decode("ascii")},indent=2));return
    raise ValueError("CI_USAGE")

if __name__=="__main__":main()
