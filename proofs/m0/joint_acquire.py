"""D-173 dormant dependency acquisition primitives. CLI runs offline tests only."""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import time
import unittest
from unittest.mock import Mock

M = 1024**2
ADVISORY = 'https://registry.npmjs.org/-/npm/v1/security/advisories/bulk'
ARCHIVE = 'https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz'
SIZE = 6560075
SHA = '6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451'
CODES = {6:'DNS',7:'CONNECT',18:'PARTIAL',23:'WRITE',28:'TIMEOUT',35:'TLS',47:'REDIRECT',51:'CERTIFICATE',52:'EMPTY_REPLY',55:'SEND',56:'RECEIVE',60:'CERTIFICATE',63:'SIZE_CAP'}
FORMAT = '%{http_code}\n%{size_download}\n%header{content-length}\n%header{content-encoding}\n'


def need(ok, code):
    if not ok: raise ValueError(code)


def directory(path):
    s = path.lstat()
    need(stat.S_ISDIR(s.st_mode) and not path.is_symlink() and not getattr(s,'st_file_attributes',0)&0x400,'CACHE_PATH')


def regular(path):
    s = path.lstat()
    need(stat.S_ISREG(s.st_mode) and not path.is_symlink() and not getattr(s,'st_file_attributes',0)&0x400 and s.st_nlink==1,'CACHE_FILE')
    return s


def command(curl, url, output, body=None):
    need((url==ARCHIVE and body is None) or (url==ADVISORY and body is not None),'REQUEST_SCOPE')
    cap, seconds = (16*M,120) if url==ARCHIVE else (2*M,20)
    args=[str(curl),'-q','--silent','--show-error','--globoff','--no-netrc','--no-location','--no-ssl-auto-client-cert','--proto','=https','--proto-redir','=https','--max-redirs','0','--retry','0','--proxy','','--noproxy','*','--http1.1','--tlsv1.2','--connect-timeout','20','--max-time',str(seconds),'--max-filesize',str(cap),'--header','Accept-Encoding: identity','--header','Connection: close','--output',str(output),'--write-out',FORMAT]
    if body is not None: args+=['--header','Content-Type: application/json','--data-binary','@'+str(body)]
    args += ['--url',url]
    return args,cap,seconds


def decimal(value):
    return int(value) if re.fullmatch(r'[0-9]{1,12}',value) else None


def transfer(curl,url,root,ledger,persist,body=None,execute=subprocess.run):
    # Caller must verify and pin curl and reserve the request durably before entry.
    output=root/'response.bin';need(not output.exists() and not output.is_symlink(),'OUTPUT_EXISTS')
    args,cap,seconds=command(curl,url,output,body)
    rec={'url':url,'bytes':0,'declared_bytes':None,'status':None,'curl_exit':None,'code':'UNKNOWN'}
    ledger.append(rec);persist();start=time.monotonic()
    try:
        env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','TEMP','TMP','SYSTEMDRIVE')}
        try:p=execute(args,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=seconds+5,check=False)
        except subprocess.TimeoutExpired:raise ValueError('PROCESS_TIMEOUT') from None
        rec['curl_exit']=p.returncode
        if output.exists():rec['bytes']=regular(output).st_size
        need(rec['bytes']<=cap,'SIZE_CAP')
        if len(p.stdout)<=4096:
            try:lines=p.stdout.decode('ascii').splitlines()
            except UnicodeError:lines=[]
            if len(lines)==4:
                rec['status']=decimal(lines[0]);rec['declared_bytes']=decimal(lines[2]);rec['reported_bytes']=decimal(lines[1]);rec['encoding']='identity' if lines[3].lower() in ('','identity') else 'OTHER'
        if p.returncode:raise ValueError(CODES.get(p.returncode,'CURL_OTHER'))
        need(rec['status']==200,'HTTP_STATUS')
        need(rec.get('encoding')=='identity','ENCODING')
        need(rec.get('reported_bytes')==rec['bytes'],'BYTE_COUNT')
        need(rec['declared_bytes'] is None or rec['declared_bytes']==rec['bytes'],'CONTENT_LENGTH')
        need(lines[2]=='' or rec['declared_bytes'] is not None,'CONTENT_LENGTH')
        if url==ARCHIVE:need(rec['bytes']==SIZE,'ARCHIVE_LENGTH')
        raw=output.read_bytes();need(len(raw)==rec['bytes'],'BYTE_COUNT')
        rec['sha256']=hashlib.sha256(raw).hexdigest();rec['code']='OK'
        return raw
    except (Exception,KeyboardInterrupt) as e:
        if output.exists():
            try:rec['bytes']=regular(output).st_size
            except (OSError,ValueError):rec['output_held']=True
        rec['code']=str(e) if isinstance(e,ValueError) and re.fullmatch('[A-Z_]{1,64}',str(e)) else 'TRANSFER_HELD'
        raise
    finally:
        rec['ms']=round((time.monotonic()-start)*1000,2);persist()


def cache_read(path,verify,size=SIZE,digest=SHA):
    directory(path.parent);need(regular(path).st_size==size,'CACHE_LENGTH')
    raw=path.read_bytes();need(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest,'CACHE_HASH')
    verify(raw) # full archive inventory, SHA512, expansion, licence and assets, not just SHA256
    return raw


def cache_promote(path,raw,verify,size=SIZE,digest=SHA):
    directory(path.parent);need(not path.exists() and not path.is_symlink(),'CACHE_EXISTS')
    need(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest,'ARCHIVE_HASH');verify(raw)
    fd,tmp=tempfile.mkstemp(prefix='stage-',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
        # Same-volume exclusive hard link: no overwrite, atomic publication, no partial file at target.
        os.link(tmp,path);os.unlink(tmp)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)


class Regression(unittest.TestCase):
    def fake(self,code,data,meta):
        def execute(args,**kw):
            Path(args[args.index('--output')+1]).write_bytes(data)
            return subprocess.CompletedProcess(args,code,meta,b'private')
        return Mock(side_effect=execute)
    def test_command(self):
        a,cap,t=command('curl.exe',ARCHIVE,Path('out'));self.assertEqual((cap,t),(16*M,120));self.assertEqual(a[1],'-q');self.assertNotIn('--location',a);self.assertNotIn('--insecure',a);self.assertIn('--no-ssl-auto-client-cert',a);self.assertIn('--no-netrc',a);self.assertIn('--no-location',a);self.assertIn('--http1.1',a);self.assertEqual(a[a.index('--retry')+1],'0')
        with self.assertRaisesRegex(ValueError,'REQUEST_SCOPE'):command('curl.exe','https://example.invalid',Path('out'))
    def test_advisory(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=[];f=self.fake(0,b'{}',b'200\n2\n2\n\n');self.assertEqual(transfer('curl.exe',ADVISORY,root,r,lambda:None,root/'body',f),b'{}');self.assertEqual(r[0]['code'],'OK');f.assert_called_once()
    def test_faults(self):
        for exit,expected in [(18,'PARTIAL'),(28,'TIMEOUT'),(35,'TLS'),(56,'RECEIVE'),(60,'CERTIFICATE'),(63,'SIZE_CAP')]:
            with self.subTest(exit=exit),tempfile.TemporaryDirectory() as d:
                r=[];f=self.fake(exit,b'abc',b'200\n3\n10\n\n')
                with self.assertRaisesRegex(ValueError,expected):transfer('curl.exe',ARCHIVE,Path(d),r,lambda:None,execute=f)
                self.assertEqual((r[0]['bytes'],r[0]['declared_bytes'],r[0]['code']),(3,10,expected));f.assert_called_once()
    def test_short_success(self):
        with tempfile.TemporaryDirectory() as d:
            r=[];f=self.fake(0,b'abc',b'200\n3\n3\n\n')
            with self.assertRaisesRegex(ValueError,'ARCHIVE_LENGTH'):transfer('curl.exe',ARCHIVE,Path(d),r,lambda:None,execute=f)
    def test_redirect(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'HTTP_STATUS'):transfer('curl.exe',ARCHIVE,Path(d),[],lambda:None,execute=self.fake(0,b'',b'302\n0\n0\n\n'))
    def test_declared_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            r=[]
            with self.assertRaisesRegex(ValueError,'CONTENT_LENGTH'):transfer('curl.exe',ADVISORY,Path(d),r,lambda:None,Path(d)/'body',self.fake(0,b'{}',b'200\n2\n3\n\n'))
    def test_process_timeout(self):
        with tempfile.TemporaryDirectory() as d:
            r=[];f=Mock(side_effect=subprocess.TimeoutExpired('curl',25))
            with self.assertRaisesRegex(ValueError,'PROCESS_TIMEOUT'):transfer('curl.exe',ADVISORY,Path(d),r,lambda:None,Path(d)/'body',f)
            self.assertEqual(r[0]['code'],'PROCESS_TIMEOUT');f.assert_called_once()
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive';raw=b'abc';sha=hashlib.sha256(raw).hexdigest();v=Mock();cache_promote(p,raw,v,3,sha);self.assertEqual(cache_read(p,v,3,sha),raw);self.assertEqual(v.call_count,2)
            with self.assertRaisesRegex(ValueError,'CACHE_EXISTS'):cache_promote(p,raw,v,3,sha)
            p.write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'CACHE_HASH'):cache_read(p,v,3,sha)
    def test_no_failed_promotion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive';raw=b'abc';sha=hashlib.sha256(raw).hexdigest();v=Mock(side_effect=ValueError('INVENTORY'))
            with self.assertRaisesRegex(ValueError,'INVENTORY'):cache_promote(p,raw,v,3,sha)
            self.assertEqual(list(Path(d).iterdir()),[])
    def test_link_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'archive';q=Path(d)/'other';q.write_bytes(b'abc');os.link(q,p)
            with self.assertRaisesRegex(ValueError,'CACHE_FILE'):cache_read(p,Mock(),3,hashlib.sha256(b'abc').hexdigest())


if __name__=='__main__':unittest.main(verbosity=2)
