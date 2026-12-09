"""Bounded supplier selection for the proposed resilient routing experiment."""
import datetime
import json
import pathlib
import re
import resource
import socket
import subprocess
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

PRIMARY = "https://download.geofabrik.de/africa/south-africa/south-africa-261101.osm.pbf"
SECONDARY = "https://data.bbbike.org/osm/region/africa/south-africa/"
CAP = 512 * 1024 * 1024
TRANSIENT = {5, 6, 7, 28, 52, 55, 56}
HTTP_UNAVAILABLE = {404, 410, 429, 500, 502, 503, 504}


class Unavailable(RuntimeError):
    pass


def mark(stage, **fields):
    print("VALHALLA_SA " + json.dumps({"stage": stage, **fields}, sort_keys=True), flush=True)


def require(ok, code):
    if not ok:
        raise RuntimeError(code)


def diagnostics(url):
    host = urlsplit(url).hostname
    try:
        records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        mark("SUPPLIER_DNS", host=host, ipv4=len({x[4][0] for x in records if x[0] == socket.AF_INET}),
             ipv6=len({x[4][0] for x in records if x[0] == socket.AF_INET6}))
    except socket.gaierror as exc:
        mark("SUPPLIER_DNS", host=host, errno=exc.errno)
        raise Unavailable("DNS") from None


def curl(url, path, cap, stage, deadline, head=False):
    # Absolute trusted system curl; no user curlrc, proxy, redirect or retry.
    remaining = int(deadline - time.monotonic())
    require(remaining > 0, "ACQUISITION_TIME")
    args = ["/usr/bin/curl", "--disable", "--ipv4", "--noproxy", "*", "--proto", "=https",
            "--silent", "--show-error", "--connect-timeout", "15", "--max-time", str(remaining),
            "--output", str(path),
            "--write-out", "%{http_code} %{size_download} %{time_connect} %{time_appconnect} %{ssl_verify_result}",
            "--user-agent", "LaPioche-Logistique-bounded-research/1.0"]
    if head:
        args.append("--head")  # Content-Length is resource size, not header bytes.
    else:
        args += ["--max-filesize", str(cap)]
    args += ["--url", url]
    require(not path.exists(), "OUTPUT_EXISTS")
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE, (cap, cap))
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=remaining+5, preexec_fn=limit)
    except subprocess.TimeoutExpired:
        mark(stage, category="PROCESS_TIMEOUT")
        raise Unavailable("PROCESS_TIMEOUT") from None
    fields = p.stdout.strip().split()
    status = int(fields[0]) if fields and re.fullmatch(r"\d{3}", fields[0]) else 0
    mark(stage, curl_exit=p.returncode, http_status=status,
         bytes=path.stat().st_size if path.exists() else 0,
         connect_seconds=fields[2] if len(fields)==5 else None,
         tls_seconds=fields[3] if len(fields)==5 else None)
    # Never fall back on a TLS, redirect, size, local-write or integrity failure.
    if (p.returncode in TRANSIENT and status in (0, 200)) or (p.returncode == 0 and status in HTTP_UNAVAILABLE):
        raise Unavailable("SUPPLIER_UNAVAILABLE")
    require(p.returncode == 0 and status == 200, "CURL_OR_HTTP_POLICY")
    require(path.is_file() and 0 < path.stat().st_size <= cap, "CURL_SIZE")
    return path


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.extend(v for k,v in attrs if k == "href" and v)


def bbbike_target(html):
    parser = Links()
    parser.feed(html)
    urls = set()
    prefix = urlsplit(SECONDARY).path
    for href in parser.hrefs:
        if any(ord(c) < 33 or ord(c) > 126 for c in href) or any(c in href for c in ("?", "#", "\\", "%")):
            continue
        url = urljoin(SECONDARY, href)
        p = urlsplit(url)
        if p.scheme != "https" or p.netloc != "data.bbbike.org" or not p.path.startswith(prefix):
            continue
        name = p.path[len(prefix):]
        if re.fullmatch(r"(?:south-africa|SouthAfrica)(?:-\d{6})?\.osm\.pbf", name):
            urls.add(url)
    require(len(urls)==1, "BBBIKE_PBF_LINK_NOT_UNIQUE")
    return urls.pop()


def fetch_graph(work, validate):
    # One shared acquisition budget across both suppliers; conditional fallback only.
    deadline = time.monotonic() + 360
    for supplier in ("geofabrik", "bbbike"):
        supplier_deadline = min(deadline, time.monotonic() + 180) if supplier == "geofabrik" else deadline
        headfile = work / (supplier + ".headers")
        partial = work / (supplier + ".pbf.part")
        try:
            url = PRIMARY
            if supplier == "bbbike":
                diagnostics(SECONDARY)
                listing = curl(SECONDARY, work / "bbbike.html", 1024*1024,
                               "BBBIKE_LISTING", supplier_deadline)
                url = bbbike_target(listing.read_text(encoding="utf-8"))
            else:
                diagnostics(url)
            curl(url, headfile, 64*1024, supplier.upper()+"_HEAD", supplier_deadline, head=True)
            lengths = re.findall(rb"(?im)^content-length:\s*(\d+)\s*$", headfile.read_bytes())
            require(len(lengths)==1 and 0<int(lengths[0])<=CAP, "GRAPH_HEAD_SIZE")
            curl(url, partial, CAP, supplier.upper()+"_GET", supplier_deadline)
            require(partial.stat().st_size == int(lengths[0]), "GRAPH_SIZE_CHANGED")
        except Unavailable:
            mark("SUPPLIER_UNAVAILABLE", supplier=supplier)
            # Only delete our own disposable partial file. No retry of that supplier.
            if partial.exists():
                partial.unlink()
            if supplier == "geofabrik":
                continue
            raise RuntimeError("BOTH_SUPPLIERS_UNAVAILABLE") from None
        # Validation is deliberately outside the fallback handler.
        validate(partial, supplier)
        partial.rename(work / "sa.osm.pbf")
        mark("GRAPH_SUPPLIER_SELECTED", supplier=supplier, url=url,
             attribution="OpenStreetMap contributors; ODbL 1.0",
             bytes=(work / "sa.osm.pbf").stat().st_size)
        return
    raise RuntimeError("NO_GRAPH")
