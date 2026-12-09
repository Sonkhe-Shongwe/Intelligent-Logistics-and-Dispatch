import gzip
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from muizenberg_bbbike_intake import audit, CAP, fetch_file, download_target

BODY = '<bounds minlon="18.457" minlat="-34.11578" maxlon="18.48119" maxlat="-34.09683"/><node id="1" lat="-34.106" lon="18.468"/><node id="2" lat="-34.107" lon="18.469"/><way id="3"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/><tag k="maxheight" v="2.5"/></way><relation id="4"><member type="way" ref="3" role="from"/><member type="node" ref="2" role="via"/><member type="way" ref="3" role="to"/><tag k="type" v="restriction"/></relation>'

def fixture(body=BODY):
    return gzip.compress(('<osm version="0.6">'+body+'</osm>').encode())

class Tests(unittest.TestCase):
    def test_valid(self):
        r=audit(fixture());self.assertEqual(r['status'],'STRUCTURE_ONLY');self.assertEqual(r['counts']['restriction_relations'],1);self.assertIsNone(r['snapshot']);self.assertEqual(r['actual_parity'],'NOT_RUN')
    def test_missing_node(self):
        r=audit(fixture(BODY.replace('<nd ref="2"/>','<nd ref="9"/>')));self.assertEqual(r['status'],'STRUCTURE_HELD');self.assertEqual(r['counts']['missing_way_nodes'],1)
    def test_missing_member(self):
        r=audit(fixture(BODY.replace('ref="3" role="to"','ref="9" role="to"')));self.assertEqual(r['status'],'STRUCTURE_HELD');self.assertEqual(r['counts']['missing_restriction_members'],1)
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,'DUPLICATE_ELEMENT'): audit(fixture(BODY+'<node id="1" lat="0" lon="0"/>'))
    def test_bounds(self):
        with self.assertRaisesRegex(ValueError,'BOUNDS_MISMATCH'): audit(fixture(BODY.replace('18.457','18.450')))
    def test_missing_bounds(self):
        self.assertEqual(audit(fixture(BODY[BODY.index('<node'):]))['status'],'STRUCTURE_HELD')
    def test_dtd(self):
        with self.assertRaisesRegex(ValueError,'XML_DECLARATION_FORBIDDEN'): audit(gzip.compress(b'<!DOCTYPE osm [<!ENTITY x "a">]><osm version="0.6"/>'))
    def test_cap(self):
        with self.assertRaisesRegex(ValueError,'DECODED_CAP'): audit(fixture(BODY+' '*(CAP+1)))
        with self.assertRaisesRegex(ValueError,'GZIP_INPUT'): audit(b'x'*(CAP+1))
    def test_truncated(self):
        with self.assertRaises(EOFError): audit(fixture()[:-5])
    def test_metadata(self):
        with self.assertRaisesRegex(ValueError,'CONTRIBUTOR_METADATA'): audit(fixture(BODY.replace('id="1"','id="1" uid="5"')))

    def test_download_url(self):
        u='https://download.bbbike.org/osm/extract/test.osm.gz'
        self.assertEqual(download_target(u),('download.bbbike.org','/osm/extract/test.osm.gz'))
        for bad in ('http://download.bbbike.org/osm/extract/test.osm.gz',u+'?a=b','https://example.com/osm/extract/test.osm.gz'):
            with self.assertRaisesRegex(ValueError,'SUPPLIER_URL'): download_target(bad)
    def download(self,status=200,size=None,raw=None):
        data=fixture() if raw is None else raw
        with TemporaryDirectory() as tmp, patch('muizenberg_bbbike_intake.http.client.HTTPSConnection') as factory:
            root=Path(tmp)/'session'
            response=factory.return_value.getresponse.return_value
            response.status=status
            response.getheader.side_effect=lambda k,d=None: {'Content-Length':str(len(data) if size is None else size)}.get(k,d)
            response.read.return_value=data
            url='https://download.bbbike.org/osm/extract/test.osm.gz'
            if status!=200 or size is not None:
                with self.assertRaises(ValueError): fetch_file(url,root)
                self.assertFalse((root/'extract.osm.gz').exists())
                response.read.assert_not_called()
            else:
                self.assertEqual(fetch_file(url,root)['status'],'STRUCTURE_ONLY')
                self.assertEqual((root/'extract.osm.gz').read_bytes(),data)
            with self.assertRaises(FileExistsError): fetch_file(url,root)
            self.assertEqual(factory.return_value.request.call_count,1)
    def test_download_success(self): self.download()
    def test_download_redirect(self): self.download(status=302)
    def test_download_oversize(self): self.download(size=CAP+1)

if __name__=='__main__':
    unittest.main()
