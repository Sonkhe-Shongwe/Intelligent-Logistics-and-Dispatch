import errno
import socket
import ssl
import urllib.error
import unittest
from valhalla_transport_diagnostics import classify


class TransportTests(unittest.TestCase):
    def test_http(self):
        self.assertEqual(classify(urllib.error.HTTPError('https://example.invalid/private', 503, 'secret', {}, None)), {'category': 'HTTP', 'status': 503})

    def test_dns(self):
        self.assertEqual(classify(urllib.error.URLError(socket.gaierror(socket.EAI_NONAME, 'private'))), {'category': 'DNS', 'errno': socket.EAI_NONAME})

    def test_tls(self):
        self.assertEqual(classify(urllib.error.URLError(ssl.SSLError(1, 'private'))), {'category': 'TLS', 'errno': 1})

    def test_cert(self):
        exc = ssl.SSLCertVerificationError(1, 'private')
        exc.verify_code = 20
        self.assertEqual(classify(urllib.error.URLError(exc)), {'category': 'TLS_CERTIFICATE', 'verify_code': 20})

    def test_timeout(self):
        self.assertEqual(classify(urllib.error.URLError(TimeoutError('private'))), {'category': 'TIMEOUT'})

    def test_socket_errors(self):
        for code, name in [(errno.ECONNREFUSED, 'CONNECTION_REFUSED'), (errno.ECONNRESET, 'CONNECTION_RESET'), (errno.ENETUNREACH, 'NETWORK_UNREACHABLE'), (errno.EHOSTUNREACH, 'HOST_UNREACHABLE'), (errno.ETIMEDOUT, 'TIMEOUT'), (errno.EPIPE, 'BROKEN_PIPE')]:
            with self.subTest(code=code):
                self.assertEqual(classify(urllib.error.URLError(OSError(code, 'private')))['category'], name)

    def test_unknown_safe(self):
        self.assertEqual(classify(urllib.error.URLError('https://example.invalid/private?secret=x')), {'category': 'UNCLASSIFIED_TRANSPORT'})


if __name__ == '__main__':
    unittest.main()
