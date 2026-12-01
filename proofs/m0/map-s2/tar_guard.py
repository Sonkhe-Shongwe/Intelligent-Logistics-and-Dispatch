"""Exact D-149 strict TAR primitives; source slice from blob 391c097150ddb9893a939c931b1a8c66e791acb0. No I/O on import."""
import base64,hashlib,gzip,io,re
class Hold(Exception):pass
def need(ok,msg):
    if not ok:raise Hold(msg)
def verify_hash(data,pin):
    need("sha512-"+base64.b64encode(hashlib.sha512(data).digest()).decode()==pin,"SHA512_MISMATCH")
def inflate(data,cap):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as z:
        out=bytearray()
        while len(out)<cap:
            chunk=z.read(min(65536,cap-len(out)))
            if not chunk:return bytes(out)
            out.extend(chunk)
        # An exact-cap stream is conservatively held instead of decompressing beyond cap.
        raise Hold("EXPANDED_CAP")
def octal(b):
    s=b.strip(b"\0 ")
    need(bool(re.fullmatch(rb"[0-7]+",s)),"TAR_NUMERIC")
    return int(s,8)
def safe_name(p):
    need(isinstance(p,str) and len(p)<=512 and p.startswith("package/") and not any(ord(c)<32 or ord(c)==127 for c in p) and "\\" not in p and ":" not in p,"UNSAFE_PATH")
    parts=p.split("/")
    need(all(x not in ("",".","..") and not x.endswith((" ",".")) and not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",x) for x in parts),"UNSAFE_PATH")
    return p
def inspect_tar(raw,limit):
    need(len(raw)%512==0,"TAR_ALIGNMENT")
    pos=0;files={};seen=set();entries=0
    while pos+512<=len(raw):
        h=raw[pos:pos+512];pos+=512
        if h==b"\0"*512:
            need(len(raw)-pos>=512 and not any(raw[pos:]),"TAR_TRAILER");return files,entries
        entries+=1;need(entries<=limit,"ENTRY_CAP")
        need(octal(h[148:156])==sum(h[:148])+8*32+sum(h[156:]),"TAR_CHECKSUM")
        # No PAX/GNU extensions, links, sparse records or device entries.
        need(h[156:157] in (b"0",b"\0"),"NONREGULAR_ENTRY")
        need(h[257:263] in (b"ustar\0",b"ustar ",b"\0"*6),"TAR_FORMAT")
        need(not any(h[157:257]),"LINK_METADATA")
        def field(v):
            a,sep,b=v.partition(b"\0");need(not any(b),"AMBIGUOUS_NAME");return a.decode("utf-8",errors="strict")
        name=field(h[:100]);prefix=field(h[345:500])
        if prefix:
            need(h[257:263]==b"ustar\0","AMBIGUOUS_PREFIX");name=prefix+"/"+name
        name=safe_name(name);key=name.casefold();need(key not in seen,"DUPLICATE_PATH");seen.add(key)
        size=octal(h[124:136]);end=pos+size;pad=pos+((size+511)//512)*512
        need(pad<=len(raw) and not any(raw[end:pad]),"TAR_MEMBER_BOUNDS")
        files[name]=(pos,end);pos=pad
    raise Hold("TAR_NO_TRAILER")
def native_magic(b):
    return b.startswith((b"MZ",b"\x7fELF",b"\x00asm",b"\xfe\xed\xfa\xce",b"\xce\xfa\xed\xfe",b"\xfe\xed\xfa\xcf",b"\xcf\xfa\xed\xfe",b"\xca\xfe\xba\xbe",b"\xbe\xba\xfe\xca",b"\xca\xfe\xba\xbf",b"\xbf\xba\xfe\xca",b"!<arch>\n",b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"))
