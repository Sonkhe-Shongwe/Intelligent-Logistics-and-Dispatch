"""D-131: identical D-130 archives, inert target XML only; upstream notices already matched."""
import base64, datetime as dt, hashlib, json, os, pathlib, re, shutil, ssl, stat, sys, tempfile, time
import urllib.error, urllib.request, xml.etree.ElementTree as ET, zipfile
OP="LAP-P013-SIGNALR-RIGHTS-BUILDTEXT-ONCE-20261129-D131"
BRANCH="refs/heads/qa/p0-13-signalr-rights-buildtext-d131-20261129"
PINS={
  "microsoft.extensions.dependencyinjection": {
    "bytes": 349626,
    "sha256": "dab1222fd1f7854869ed0c7302f85456c333370115223ab8224b2f5d2bfb6218",
    "sha512": "ksorDyXnMansZdnvkdQ7tVT355WZu5i4TbBZ/dmzB9RMNi5vvu+fpPZmWnQPOpx2NZCpYQ72WLKbqSngmnexVQ==",
    "signed_content": "7DUIgHeJpBs1RG0hYwWDOImXP03+uPrV5KtyUPxrZsiWadlg95aYijNKCZ2j2UmufQAmN6XEQfx4B/J6TuE7lg==",
    "targets": [
      {
        "path": "buildTransitive/netcoreapp2.0/Microsoft.Extensions.DependencyInjection.targets",
        "bytes": 696,
        "sha256": "a27f8225ebac7bf5478cb7236c29d30a64ed50c48f6a5fe51258f8ea4a78b21d"
      },
      {
        "path": "buildTransitive/net461/Microsoft.Extensions.DependencyInjection.targets",
        "bytes": 696,
        "sha256": "e1b0d54dadd1cb10da9c99cc2522ef41022e679ebc09fd083b6fb99d657ff11a"
      }
    ]
  },
  "microsoft.extensions.dependencyinjection.abstractions": {
    "bytes": 283999,
    "sha256": "0192135c4c8cf40f6287c64e482e0d0c0e5ee2893ae1624e79f91c034e7b06e2",
    "sha512": "/BgAnpJqGZShUhmN819eO638XinCiSfAhd6msE/Wa3Hp18bj+9YpV7PQiZRXtUYlEWy+fuR8dKCGDxuTtmG1Tw==",
    "signed_content": "KczR2nV7ooeimtZxAawPht/FJUHnX+uoWy7y4pba+iaRQBwUM2NwtiqZg+/FpZDHUf2RkkzveGkhMTWDNzmDUA==",
    "targets": [
      {
        "path": "buildTransitive/netcoreapp2.0/Microsoft.Extensions.DependencyInjection.Abstractions.targets",
        "bytes": 735,
        "sha256": "6448a50c1a0777786b8dee23cd4f7d4240c1355feaa15a2db2bc2c4282f3b920"
      },
      {
        "path": "buildTransitive/net461/Microsoft.Extensions.DependencyInjection.Abstractions.targets",
        "bytes": 735,
        "sha256": "d6eec3829df52109a0ae361e59daaf242b391bcbf30d5f1307ec585ac5b1e4bf"
      }
    ]
  },
  "microsoft.extensions.logging": {
    "bytes": 228236,
    "sha256": "35248b4aa3017ab98ec3bc7ef63ab4029c7ea208fd5833dc7d6ec01b78f07f04",
    "sha512": "pImcV5GyMudgKp/86Oh/hHSF/gEFZsY+QLU4hBcpCNORw4cykfUiKcNJL2BN/QEE+dLhwSC+kazdhEpTlIranw==",
    "signed_content": "Vya6t+hqCLeoZsbsJo5FzrEoOTK7syIeuaxLl3F8QagD3sXVxAQgmVEq5+jaA4gQ4yreg27fZ8gJH96bWtxoBQ==",
    "targets": [
      {
        "path": "buildTransitive/netcoreapp2.0/Microsoft.Extensions.Logging.targets",
        "bytes": 660,
        "sha256": "74cf2c32b34200fe99b9f5d638f3db839daf2c4a986055c4ea51ed6d3a626c29"
      },
      {
        "path": "buildTransitive/net461/Microsoft.Extensions.Logging.targets",
        "bytes": 660,
        "sha256": "2302629765e35f5f9e96f1b86e213cdad513d086e6388e335c4e09497c5f1c88"
      }
    ]
  },
  "microsoft.extensions.logging.abstractions": {
    "bytes": 807959,
    "sha256": "e4f897f294eaf318276f6e5d16fbd5b9fc5465d9b088007416beef94062f098b",
    "sha512": "BxDcU6n0HWlprUFwWrpkNocsSmojQT9hb+mwDqKdk3CtwTuynGPM0zmRLoWXrE7Z/6QYK5TAVcGLPRp/qukYBg==",
    "signed_content": "s5xzXGWqqlmmThMnQ1rnmL7QLwbluB2JqX9NaK8C9HPuHzN7kfmiddTRbwts5rQssATkh2B18RrofjeUD8g14A==",
    "targets": [
      {
        "path": "buildTransitive/netstandard2.0/Microsoft.Extensions.Logging.Abstractions.targets",
        "bytes": 1507,
        "sha256": "956112ab4506f26794830ff56d0ba43098fb7dd5fe4753f505963e0e20960ea5"
      },
      {
        "path": "buildTransitive/net8.0/Microsoft.Extensions.Logging.Abstractions.targets",
        "bytes": 1507,
        "sha256": "956112ab4506f26794830ff56d0ba43098fb7dd5fe4753f505963e0e20960ea5"
      },
      {
        "path": "buildTransitive/net462/Microsoft.Extensions.Logging.Abstractions.targets",
        "bytes": 1507,
        "sha256": "956112ab4506f26794830ff56d0ba43098fb7dd5fe4753f505963e0e20960ea5"
      },
      {
        "path": "buildTransitive/netcoreapp2.0/Microsoft.Extensions.Logging.Abstractions.targets",
        "bytes": 699,
        "sha256": "c06c1fe9aa88ff117f85c81903dded76c7cb71fae7dd5b86f993d11465d74a64"
      },
      {
        "path": "buildTransitive/net461/Microsoft.Extensions.Logging.Abstractions.targets",
        "bytes": 699,
        "sha256": "3ed8142cf9a6c82879ecd3bf7790796d744f525157116e0a47a65b979feae1a0"
      }
    ]
  },
  "microsoft.extensions.options": {
    "bytes": 491672,
    "sha256": "f0987e03909500400b6e916daefec5b1efe934a26ec6bf5f060a918d56b4fa63",
    "sha512": "SoCO6AnicoTxVNgs3n10QZh4t9aXzHPdkzytW6yLng53y6WVeP81JVlmmBlXVBhgE0Qpx2mz3aEMUewKsSMQWw==",
    "signed_content": "vF3ghTChyyX3BDqRFUurk+fn8vZySFmWHm4vIeeOQbBrjnPqWrr5ceyCb1jrGpMasYdcK9IuJskLVQZWBfNxCg==",
    "targets": [
      {
        "path": "buildTransitive/netstandard2.0/Microsoft.Extensions.Options.targets",
        "bytes": 1377,
        "sha256": "d9ae5ef417cf1993c1f7ab2b0373711f7bb131013b321054c078c63135480ddd"
      },
      {
        "path": "buildTransitive/net8.0/Microsoft.Extensions.Options.targets",
        "bytes": 1377,
        "sha256": "d9ae5ef417cf1993c1f7ab2b0373711f7bb131013b321054c078c63135480ddd"
      },
      {
        "path": "buildTransitive/net462/Microsoft.Extensions.Options.targets",
        "bytes": 1377,
        "sha256": "d9ae5ef417cf1993c1f7ab2b0373711f7bb131013b321054c078c63135480ddd"
      },
      {
        "path": "buildTransitive/netcoreapp2.0/Microsoft.Extensions.Options.targets",
        "bytes": 660,
        "sha256": "ff0fc789b857c5bc2dfa1eee8c8669dd86115b012f7cf816174185a4af41b157"
      },
      {
        "path": "buildTransitive/net461/Microsoft.Extensions.Options.targets",
        "bytes": 660,
        "sha256": "1ae02cf62b78609d5c035a05c5441fbd03eaef5fe442b9fe073c391104a2dd81"
      }
    ]
  },
  "microsoft.extensions.primitives": {
    "bytes": 207121,
    "sha256": "5be133916801ba62ce03dde9367b7a88e0bebf99f844b598fd22b4f6f360f6c5",
    "sha512": "M4UJKPQVXS4uIIf7g3cEyPTSau0hKWp6wXdFOoZ9i7+wiAcfieAjveY0qk1JY03c3Opxj3r+iLRzTKdfXLAAsw==",
    "signed_content": "NjzLiZ1/bYx8VwLqHxNnCfDTQQbCY7P1dwT7JM5FiANiaSfI6UKHi0/sla+jyRbOIbPAMJkhWQ/9pH3tMf+IrQ==",
    "targets": [
      {
        "path": "buildTransitive/netcoreapp2.0/Microsoft.Extensions.Primitives.targets",
        "bytes": 669,
        "sha256": "00fc47073d025c147f6f755a588aa93aab540394592c46bbf849d92602359c00"
      },
      {
        "path": "buildTransitive/net461/Microsoft.Extensions.Primitives.targets",
        "bytes": 669,
        "sha256": "7e81d5ebce5533e08820aeff3e7263d24d3203ca3bc92e0790fe4a36deaf46e6"
      }
    ]
  }
}
M=1024**2
START=time.monotonic()
R={"operation_id":OP,"run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"status":"HELD","requests":[],"packages":[],"archive_bytes":0,"expanded_bytes":0,"peak_observed_temporary_bytes":0,"restore_build_runtime":False,"executable_members_read":False,"fresh_audit":False,"signature_reverification":False,"artifact_upload":False,"persistent_cache":False,"notice_source_match_sha256":["307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9","6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21"],"started_utc":dt.datetime.now(dt.timezone.utc).isoformat()}
class Hold(RuntimeError): pass
def need(ok,msg):
    if not ok: raise Hold(msg)
def deadline():
    need(time.monotonic()-START<420,"CONTROLLER_DEADLINE")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,msg,headers,fp)
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
def sample(root):
    deadline()
    total=0
    for p in root.rglob("*"):
        need(not p.is_symlink(),"TEMP_SYMLINK")
        if p.is_file(): total+=p.stat().st_size
    R["peak_observed_temporary_bytes"]=max(R["peak_observed_temporary_bytes"],total)
    need(total<=512*M,"TEMP_CAP")
def download(ident,pin,path,root):
    deadline()
    need(ident in PINS and len(R["requests"])<6,"REQUEST_CAP")
    url="https://api.nuget.org/v3-flatcontainer/"+ident+"/10.0.15/"+ident+".10.0.15.nupkg"
    need(all(x["url"]!=url for x in R["requests"]),"DUPLICATE_GET")
    cap=min(16*M,64*M-R["archive_bytes"],pin["bytes"])
    need(cap==pin["bytes"] and cap>0,"ARCHIVE_CAP")
    rec={"url":url,"status":None,"bytes":0}
    R["requests"].append(rec)
    h256=hashlib.sha256(); h512=hashlib.sha512(); start=time.monotonic()
    try:
        req=urllib.request.Request(url,method="GET",headers={"Accept-Encoding":"identity","User-Agent":"LaPioche-D131-text-only/1.0"})
        with OPENER.open(req,timeout=30) as resp,path.open("xb") as out:
            rec["status"]=resp.status
            need(resp.status==200 and resp.geturl()==url and resp.headers.get("Content-Encoding","identity").lower()=="identity","ARCHIVE_HTTP")
            length=resp.headers.get("Content-Length")
            need(length is not None and length.isdigit() and int(length)==cap,"ARCHIVE_LENGTH")
            while rec["bytes"]<cap:
                deadline()
                need(time.monotonic()-start<30,"REQUEST_DEADLINE")
                block=resp.read(min(65536,cap-rec["bytes"]))
                need(bool(block),"TRUNCATED")
                out.write(block);h256.update(block);h512.update(block)
                rec["bytes"]+=len(block);R["archive_bytes"]+=len(block)
                sample(root)
            need(time.monotonic()-start<=30,"REQUEST_DEADLINE")
        rec["sha256"]=h256.hexdigest();rec["sha512"]=base64.b64encode(h512.digest()).decode("ascii")
        need(rec["bytes"]==pin["bytes"] and rec["sha256"]==pin["sha256"] and rec["sha512"]==pin["sha512"],"D130_ARCHIVE_IDENTITY")
    except urllib.error.HTTPError as e:
        rec["status"]=e.code;e.close()
        raise Hold("HTTP_STATUS_"+str(e.code)) from None
    finally:
        rec["elapsed_seconds"]=round(time.monotonic()-start,6)
    return rec
def local(tag): return tag.rsplit("}",1)[-1]
def inspect(path,pin,item):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();total=sum(x.file_size for x in infos)
        need(0<len(infos)<=5000 and total<=128*M and R["expanded_bytes"]+total<=256*M,"ZIP_EXPANSION")
        R["expanded_bytes"]+=total
        seen=set()
        for info in infos:
            deadline()
            name=info.filename;key=name.casefold().rstrip("/")
            need(name and not name.startswith("/") and "\\" not in name and ":" not in name and
                 all(x not in ("",".","..") and not x.endswith((" ",".")) for x in name.rstrip("/").split("/")) and not any(ord(x)<32 for x in name),"ZIP_PATH")
            need(key not in seen,"ZIP_DUPLICATE");seen.add(key)
            need(stat.S_IFMT((info.external_attr>>16)&0xffff) in (0,stat.S_IFREG,stat.S_IFDIR) and not(info.flag_bits&1),"ZIP_LINK_OR_ENCRYPTION")
            need(info.file_size<=max(info.compress_size,1)*1000,"ZIP_RATIO")
        actual={x.filename for x in infos if x.filename.lower().endswith(".targets")}
        expected={x["path"] for x in pin["targets"]}
        need(actual==expected,"TARGET_PATH_SET")
        for row in pin["targets"]:
            deadline()
            info=z.getinfo(row["path"])
            need(info.file_size==row["bytes"] and info.file_size<=16384,"TARGET_SIZE")
            data=z.read(info)
            need(len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"],"D130_TEXT_IDENTITY")
            txt=data.decode("utf-8-sig",errors="strict")
            need("<!DOCTYPE" not in txt.upper() and "<!ENTITY" not in txt.upper(),"XML_DECLARATION")
            root=ET.fromstring(txt)
            need(local(root.tag)=="Project","XML_ROOT")
            nodes=[]
            def walk(node,parent):
                deadline()
                tag=local(node.tag);attrs=dict(node.attrib)
                nodes.append({"tag":tag,"parent":parent,"attributes":attrs,"text":(node.text or "").strip()})
                need(len(nodes)<=200,"XML_NODE_CAP")
                for ch in node: walk(ch,parent+"/"+tag)
            walk(root,"")
            # No evaluation; explicit deny of executable/externally imported constructs.
            dangerous=[n for n in nodes if n["tag"].lower() in ("usingtask","exec","import","importgroup","msbuild","calltarget","downloadfile","writeLinesToFile".lower())]
            item["documents"].append({**row,"nodes":nodes,"dangerous_constructs":dangerous,"semantic_review_required":True})
            if dangerous: R.setdefault("semantic_holds",[]).append({"path":row["path"],"reason":"IMPORT_OR_EXECUTABLE_CONSTRUCT"})
def main():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true" and os.environ.get("LAP_D131_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
    R["scratch_free_bytes"]=shutil.disk_usage(pathlib.Path(os.environ["RUNNER_TEMP"])).free
    need(R["scratch_free_bytes"]>=2*1024**3 and len(PINS)==6 and sum(len(x["targets"]) for x in PINS.values())==18,"SCRATCH_OR_PINS")
    root=None
    try:
        with tempfile.TemporaryDirectory(prefix="lapioche-d131-",dir=os.environ["RUNNER_TEMP"]) as tmp:
            root=pathlib.Path(tmp)
            for ident,pin in sorted(PINS.items()):
                item={"id":ident,"version":"10.0.15","d130_signed_content_sha512":pin["signed_content"],"documents":[],"status":"HELD"}
                R["packages"].append(item)
                path=root/(ident+".10.0.15.nupkg")
                try:
                    item["archive"]=download(ident,pin,path,root)
                    inspect(path,pin,item)
                    item["status"]="STATIC_TEXT_REVIEW_REQUIRED"
                finally:
                    if path.exists(): path.unlink()
                    sample(root)
            need(len(R["requests"])==6 and sum(len(p["documents"]) for p in R["packages"])==18,"DOCUMENT_COUNT")
            need(not R.get("semantic_holds"),"SEMANTIC_HOLD")
            R["status"]="STATIC_TEXT_REVIEW_REQUIRED"
    finally:
        R["cleanup"]=root is None or not root.exists()
if __name__=="__main__":
    raise SystemExit("D132_RESTORE_ONLY: consumed D131 runner disabled")

if __name__=="__main__":
    try: main()
    except Exception as e:
        R["status"]="HELD";R["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
    finally:
        R.setdefault("cleanup",True)
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        R["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
        print("LAP_D131_SIGNALR_BUILDTEXT_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="STATIC_TEXT_REVIEW_REQUIRED" and R["cleanup"] else 1)
