"""One approved dated input; retry only typed zero-response connection failures."""
import datetime
import hashlib
import json
import math
import re
import resource
import struct
import subprocess
import time
import zlib
from dataclasses import dataclass

PRIMARY = 'https://download.geofabrik.de/africa/south-africa/south-africa-261101.osm.pbf'
CAP = 512 * 1024 * 1024
TRANSIENT = {6, 7, 28, 52, 55, 56}


def require(ok, code):
    if not ok:
        raise RuntimeError(code)


def mark(stage, **data):
    print('VALHALLA_SA ' + json.dumps({'stage': stage, **data}, sort_keys=True), flush=True)


@dataclass(frozen=True)
class Outcome:
    exit: int
    http: int
    received: int
    written: int
    ssl: int

    @property
    def retryable(self):
        return self.exit in TRANSIENT and self.http == 0 and self.received == self.written == self.ssl == 0


def transport(url, path, cap, deadline, head=False):
    remaining = deadline - time.monotonic()
    require(remaining >= 0.1, 'ACQUISITION_TIME')
    require(not path.exists(), 'OUTPUT_EXISTS')
    args = ['/usr/bin/curl', '--disable', '--ipv4', '--noproxy', '*', '--proto', '=https',
            '--silent', '--show-error', '--connect-timeout', str(min(15, remaining)),
            '--max-time', str(remaining), '--output', str(path),
            '--write-out', '%{http_code} %{size_download} %{ssl_verify_result}',
            '--user-agent', 'LaPioche-Logistique-bounded-research/1.0']
    args += ['--head'] if head else ['--max-filesize', str(cap)]
    args += ['--url', url]
    def limit():
        resource.setrlimit(resource.RLIMIT_FSIZE, (cap, cap))
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=remaining, preexec_fn=limit)
    except subprocess.TimeoutExpired:
        raise RuntimeError('PROCESS_TIMEOUT') from None
    match = re.fullmatch(r'([0-9]{3}) ([0-9]+) ([0-9]+)', p.stdout.strip())
    require(match is not None, 'TRANSPORT_EVIDENCE')
    http, received, ssl = map(int, match.groups())
    written = path.stat().st_size if path.exists() else 0
    require(written <= cap and received <= cap, 'TRANSPORT_CAP')
    return Outcome(p.returncode, http, received, written, ssl)


def attempts(work, head, clock=time.monotonic, sleep=time.sleep, send=transport):
    budget = 100 if head else 600
    delays = (2, 5) if head else (2,)
    end = clock() + budget
    stage = 'GEOFABRIK_HEAD' if head else 'GEOFABRIK_GET'
    for i in range(len(delays) + 1):
        deadline = min(end, clock() + 30) if head else end
        require(deadline - clock() >= 0.1, 'ACQUISITION_TIME')
        path = work / (stage.lower() + '-' + str(i+1) + ('.headers' if head else '.part'))
        require(not path.exists(), 'OUTPUT_EXISTS')
        result = send(PRIMARY, path, 65536 if head else CAP, deadline, head)
        require(clock() <= deadline, 'ACQUISITION_TIME')
        mark(stage, ordinal=i+1, curl_exit=result.exit, http_status=result.http,
             received=result.received, written=result.written, ssl_verify=result.ssl,
             category='SUCCESS' if result.exit == 0 and result.http == 200 and result.ssl == 0 else
             'TRANSIENT_ZERO_RESPONSE' if result.retryable else 'TERMINAL_HOLD')
        if result.exit == 0 and result.http == 200 and result.ssl == 0:
            require(path.is_file() and 0 < result.written == path.stat().st_size <= (65536 if head else CAP), 'OUTPUT_SIZE')
            require(head or result.received == result.written, 'BODY_ACCOUNTING')
            return path
        require(result.retryable and (not path.exists() or path.stat().st_size == 0), 'CURL_OR_HTTP_POLICY')
        require(i < len(delays), 'TRANSIENT_EXHAUSTED')
        require(clock() + delays[i] + 0.1 <= end, 'ACQUISITION_TIME')
        sleep(delays[i])
    raise RuntimeError('TRANSIENT_EXHAUSTED')


def expected_length(path):
    raw = path.read_bytes()
    require(0 < len(raw) <= 65536, 'HEAD_CAP')
    require(len(re.findall(rb'(?im)^HTTP/\S+\s+[0-9]{3}(?:\s|$)', raw)) == 1 and
            re.match(rb'HTTP/\S+ 200(?:\s|$)', raw), 'HEAD_STATUS')
    require(raw.endswith(b'\r\n\r\n') or raw.endswith(b'\n\n'), 'HEAD_FRAMING')
    lengths = re.findall(rb'(?im)^content-length:[ \t]*(\d+)[ \t]*\r?$', raw)
    require(len(lengths) == 1 and len(lengths[0]) <= 12 and 0 < int(lengths[0]) <= CAP, 'GRAPH_HEAD_SIZE')
    return int(lengths[0])


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def varint(b, i):
    x = 0
    for k in range(10):
        require(i < len(b), 'PBF_VARINT')
        v = b[i]; i += 1; x |= (v & 127) << (7*k)
        if v < 128:
            require(k < 9 or v <= 1, 'PBF_VARINT')
            return x, i
    raise RuntimeError('PBF_VARINT')


def fields(b):
    i = 0
    while i < len(b):
        t, i = varint(b, i); k = t >> 3; w = t & 7
        require(k > 0, 'PBF_FIELD')
        if w == 0:
            v, i = varint(b, i)
        elif w in (1, 2, 5):
            if w == 2:
                n, i = varint(b, i)
            else:
                n = 8 if w == 1 else 4
            require(i+n <= len(b), 'PBF_FIELD_LENGTH')
            v = b[i:i+n]; i += n
        else:
            raise RuntimeError('PBF_WIRE')
        yield k, v


def pbf_snapshot(path):
    blocks = 0; stamp = None
    with path.open('rb') as f:
        while True:
            p = f.read(4)
            if not p:
                break
            require(len(p) == 4, 'PBF_FRAME')
            n = struct.unpack('>I', p)[0]; require(0 < n <= 65536, 'PBF_HEADER_CAP')
            h = f.read(n); require(len(h) == n, 'PBF_HEADER_TRUNCATED')
            d = dict(fields(h)); n = d.get(3, 0)
            require(isinstance(n, int) and 0 < n <= 32*1024*1024, 'PBF_BLOB_CAP')
            b = f.read(n); require(len(b) == n, 'PBF_BLOB_TRUNCATED')
            require(d.get(1) == (b'OSMHeader' if blocks == 0 else b'OSMData'), 'PBF_TYPE')
            if blocks == 0:
                z = dict(fields(b))
                if 1 in z:
                    raw = z[1]; require(isinstance(raw, bytes), 'PBF_HEADER_ENCODING')
                else:
                    require(isinstance(z.get(3), bytes) and isinstance(z.get(2), int) and 0 < z[2] <= 32*1024*1024, 'PBF_HEADER_ENCODING')
                    dec = zlib.decompressobj(); raw = dec.decompress(z[3], z[2]+1)
                    require(dec.eof and not dec.unused_data and len(raw) == z[2], 'PBF_HEADER_DECOMPRESS')
                fs = list(fields(raw)); stamp = dict(fs).get(32)
                require(isinstance(stamp, int) and 0 < stamp <= time.time()+86400, 'PBF_SNAPSHOT')
                require(b'OsmSchema-V0.6' in [v for k,v in fs if k == 4], 'PBF_SCHEMA')
            blocks += 1
    require(blocks > 1, 'PBF_EMPTY')
    snapshot = datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).isoformat()
    mark('GRAPH_FRAMING', blocks=blocks, snapshot=snapshot, scope='framing_only_not_relation_completeness')
    return snapshot


def fetch_graph(work, take=attempts):
    final = work / 'sa.osm.pbf'; receipt = work / 'graph-receipt.json'
    temp = work / 'graph-receipt.part'
    require(not any(p.exists() for p in (final, receipt, temp)), 'GRAPH_EXISTS')
    expected = expected_length(take(work, True))
    mark('GRAPH_EXPECTED_BYTES', bytes=expected, get_timeout_seconds=600)
    partial = take(work, False)
    require(partial.stat().st_size == expected, 'GRAPH_SIZE_CHANGED')
    snapshot = pbf_snapshot(partial); digest = sha(partial)
    record = {'url': PRIMARY, 'bytes': expected, 'sha256': digest, 'snapshot': snapshot}
    with temp.open('x') as f:
        json.dump(record, f, sort_keys=True)
    partial.rename(final)
    temp.rename(receipt)
    mark('GRAPH_CUSTODY', **record, attribution='OpenStreetMap contributors; ODbL 1.0')
    return record


def verify_graph(work):
    receipt = work / 'graph-receipt.json'; graph = work / 'sa.osm.pbf'
    require(receipt.is_file() and receipt.stat().st_size <= 4096 and graph.is_file(), 'GRAPH_RECEIPT')
    r = json.loads(receipt.read_text())
    require(r.get('url') == PRIMARY and type(r.get('bytes')) is int and 0 < r['bytes'] <= CAP and
            graph.stat().st_size == r['bytes'] and re.fullmatch(r'[0-9a-f]{64}', r.get('sha256', '')) and
            sha(graph) == r['sha256'] and pbf_snapshot(graph) == r.get('snapshot'), 'GRAPH_RECEIPT_MISMATCH')
    mark('GRAPH_REHASH_PASS', sha256=r['sha256'], bytes=r['bytes'])
    return r
