"""Transport mechanism diagnostic only; loopback HTTP, no external requests."""
import socket, threading, time, http.client, json

def scenario(mode):
    srv=socket.socket(); srv.bind(('127.0.0.1',0)); srv.listen(1)
    host,port=srv.getsockname()
    def serve():
        with srv:
            c,_=srv.accept()
            with c:
                f=c.makefile('rb')
                headers={}
                f.readline()
                while True:
                    l=f.readline()
                    if l in (b'\r\n',b''): break
                    k,v=l.decode().split(':',1); headers[k.lower()]=v.strip()
                f.read(int(headers.get('content-length','0')))
                if mode=='headers_stall': time.sleep(.6)
                elif mode=='body_stall':
                    c.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n');time.sleep(.6)
                else: c.sendall(b'HTTP/1.1 504 Gateway Timeout\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
    t=threading.Thread(target=serve);t.start()
    conn=http.client.HTTPConnection(host,port,timeout=.2)
    result={'case':mode,'claim':False,'http_status':None,'stage':'connect'}
    try:
        conn.connect();result['claim']=True;result['stage']='send';conn.request('POST','/diagnostic',b'test');result['stage']='headers';r=conn.getresponse();result['http_status']=r.status;result['stage']='body';r.read();result['outcome']='response'
    except TimeoutError:result['outcome']='TimeoutError'
    finally:conn.close();t.join()
    return result

if __name__ == '__main__':
    results=[scenario(m) for m in ('headers_stall','body_stall','http_504')]
    assert results[0]['claim'] and results[0]['http_status'] is None and results[0]['stage']=='headers' and results[0]['outcome']=='TimeoutError'
    assert results[1]['http_status']==200 and results[1]['stage']=='body' and results[1]['outcome']=='TimeoutError'
    assert results[2]['http_status']==504 and results[2]['outcome']=='response'
    print(json.dumps(results));print('PASS 3/3 local loopback transport scenarios, no external traffic')
