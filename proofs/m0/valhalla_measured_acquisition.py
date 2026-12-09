"""Single proven endpoint; no supplier fallback or retry."""
import re
import time
from valhalla_curl_acquisition import PRIMARY, CAP, curl, diagnostics, mark, require


def fetch_graph(work, validate):
    diagnostics(PRIMARY)
    headers = work / 'geofabrik.headers'
    partial = work / 'geofabrik.pbf.part'
    curl(PRIMARY, headers, 65536, 'GEOFABRIK_HEAD', time.monotonic()+30, head=True)
    lengths = re.findall(rb'(?im)^content-length:[ \t]*(\d+)[ \t]*\r?$', headers.read_bytes())
    require(len(lengths)==1 and 0<int(lengths[0])<=CAP, 'GRAPH_HEAD_SIZE')
    expected = int(lengths[0])
    mark('GRAPH_EXPECTED_BYTES', bytes=expected, get_timeout_seconds=600)
    start = time.monotonic()
    curl(PRIMARY, partial, CAP, 'GEOFABRIK_GET', start+600)
    require(partial.stat().st_size==expected, 'GRAPH_SIZE_CHANGED')
    validate(partial, 'geofabrik')
    partial.rename(work / 'sa.osm.pbf')
    mark('GRAPH_SUPPLIER_SELECTED', supplier='geofabrik', url=PRIMARY, bytes=expected,
         seconds=round(time.monotonic()-start, 2), attribution='OpenStreetMap contributors; ODbL 1.0')
