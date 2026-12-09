"""D254: one bounded recovery session; no native engine or routing requests."""
import datetime as dt
import hashlib
import http.client
import json
from pathlib import Path
import ssl
import subprocess
import sys
import time
import urllib.parse
from email.utils import parsedate_to_datetime
from muizenberg_graph_intake import HOST, QUERY, inspect, read_response, require
from muizenberg_http_diagnostic import http_failure

RELATIVE = '.runtime/routing/OSM-D254-MUIZENBERG-01'
TRANSIENT = (429, 502, 503, 504)


def save(path, data):
    with path.open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=True)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def root_path():
    repo = Path(__file__).resolve().parents[2]
    require(subprocess.run(['git','check-ignore','-q','--',RELATIVE],cwd=repo).returncode == 0,'NOT_IGNORED')
    require(not subprocess.check_output(['git','ls-files','--',RELATIVE],cwd=repo).strip(),'TRACKED_PATH')
    for p in (repo/'.runtime', repo/'.runtime/routing', repo/RELATIVE):
        require(not p.is_symlink() and not (hasattr(p,'is_junction') and p.is_junction()),'LINKED_PATH')
        p.mkdir(mode=0o700,exist_ok=True)
    return repo/RELATIVE


def delay_for(diagnostic, retry_after, now):
    if diagnostic['http_status'] not in TRANSIENT or diagnostic['body_hint'] in ('MEMORY_LIMIT','QUERY_PARSE_OR_STATIC_ERROR','UNAVAILABLE'):
        return None
    try:
        if retry_after is None:
            seconds = 0
        elif retry_after.isascii() and retry_after.isdigit() and len(retry_after) <= 6:
            seconds = int(retry_after)
        else:
            parsed = parsedate_to_datetime(retry_after)
            if parsed.tzinfo is None:
                return None
            seconds = (parsed-now).total_seconds()
        delay = max(60, int(seconds)+1)
        return delay if delay <= 120 else None
    except (ValueError, TypeError, OverflowError):
        return None


def attempt(root, number):
    require(number in (1,2) and (root/'run.json').is_file() and (root/f'permit-{number}.json').is_file(),'NO_PERMIT')
    if number == 2:
        first = load(root/'attempt-1/result.json')
        require(first['outcome']=='HTTP_FAILURE' and first['diagnostic']['http_status'] in TRANSIENT and type(first['retry_delay_seconds']) is int and 60<=first['retry_delay_seconds']<=120 and not (root/'attempt-1/graph.json').exists(),'RETRY_NOT_ALLOWED')
    folder = root/f'attempt-{number}'
    folder.mkdir(mode=0o700)  # exclusive; never reuse an attempt
    conn = http.client.HTTPSConnection(HOST,timeout=30,context=ssl.create_default_context())
    try:
        conn.connect()
        conn.auto_open = 0
        save(folder/'claim.json',{'attempt':number,'authority':'D-254','utc':dt.datetime.now(dt.timezone.utc).isoformat()})
        body = urllib.parse.urlencode({'data':QUERY}).encode('ascii')
        conn.request('POST','/api/interpreter',body=body,headers={'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json','Accept-Encoding':'identity','User-Agent':'LaPioche-Portfolio-Reference/1.0','Connection':'close'})
        response = conn.getresponse()
        save(folder/'http_status.json',{'http_status':response.status})
        if response.status != 200:
            diagnostic = http_failure(response)
            delay = delay_for(diagnostic,response.getheader('Retry-After'),dt.datetime.now(dt.timezone.utc))
            result = {'outcome':'HTTP_FAILURE','attempt':number,'diagnostic':diagnostic,'retry_delay_seconds':delay if number==1 else None}
        else:
            raw = read_response(response)
            receipt = inspect(raw)
            with (folder/'graph.json').open('xb') as f:
                f.write(raw)
            require(hashlib.sha256((folder/'graph.json').read_bytes()).hexdigest()==receipt['sha256'],'WRITE_VERIFY')
            result = {'outcome':'STRUCTURE_ONLY','attempt':number,'receipt':receipt}
        save(folder/'result.json',result)
        return result
    except Exception as exc:
        code = str(exc) if isinstance(exc, ValueError) and str(exc).isascii() and str(exc).isupper() and str(exc).replace("_", "").isalnum() and len(str(exc)) <= 64 else type(exc).__name__
        save(folder/'failure.json', {'error':code})
        raise
    finally:
        conn.close()


def launch(number):
    return subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--attempt',str(number)],timeout=60).returncode


def run(root):
    save(root/'run.json',{'authority':'D-254','max_attempts':2})  # one session only
    results = []
    terminal = 'HELD'
    for number in (1,2):
        save(root/f'permit-{number}.json',{'attempt':number})
        try:
            code = launch(number)
        except subprocess.TimeoutExpired:
            code = -1
        path = root/f'attempt-{number}/result.json'
        if code != 0 or not path.is_file():
            detail = {'attempt':number,'outcome':'UNKNOWN_OR_FAILED_NO_RETRY'}
            folder = path.parent
            for name in ('http_status.json','failure.json'):
                if (folder/name).is_file():
                    try:
                        detail.update(load(folder/name))
                    except (OSError, ValueError):
                        pass
            results.append(detail)
            break
        result = load(path)
        results.append(result)
        if result['outcome'] == 'STRUCTURE_ONLY':
            terminal = 'STRUCTURE_ONLY'
            break
        delay = result.get('retry_delay_seconds')
        if number != 1 or result['outcome']!='HTTP_FAILURE' or result['diagnostic']['http_status'] not in TRANSIENT or type(delay) is not int or not 60<=delay<=120:
            break
        print('Transient HTTP failure; retrying once after',delay,'seconds.',flush=True)
        time.sleep(delay)
    summary = {'authority':'D-254','status':terminal,'attempts':results,'http_claims':sum((root/f'attempt-{n}/claim.json').is_file() for n in (1,2)),'actual_parity':'NOT_RUN'}
    save(root/'terminal.json',summary)
    print(json.dumps(summary,ensure_ascii=True))
    return 0 if terminal=='STRUCTURE_ONLY' else 1


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--acquire']:
            raise SystemExit(run(root_path()))
        if len(sys.argv)==3 and sys.argv[1]=='--attempt' and sys.argv[2] in ('1','2'):
            attempt(root_path(),int(sys.argv[2]))
            raise SystemExit(0)
        raise SystemExit('Use --acquire only for the approved D254 session.')
    except Exception as exc:
        print('HELD:',type(exc).__name__,'; preserve local attempt evidence; no replay.')
        raise SystemExit(1)
