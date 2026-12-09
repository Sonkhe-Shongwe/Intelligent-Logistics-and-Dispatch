"""Mocked graph HEAD control flow; never contacts a server."""
import contextlib
import io
import unittest
import urllib.error
from unittest.mock import patch, call, MagicMock
import valhalla_sa_redirect_recovery as recovery
from valhalla_geofabrik_redirect import LATEST

TARGET = 'https://download.geofabrik.de/africa/south-africa-260801.osm.pbf'


def redirect(url, target):
    return urllib.error.HTTPError(url, 302, 'redirect', {'Location': target}, io.BytesIO(b''))


def response(url, size='1000'):
    r = MagicMock()
    r.__enter__.return_value = r
    r.status = 200
    r.geturl.return_value = url
    r.headers = {'Content-Length': size}
    return r


class PreflightTests(unittest.TestCase):
    def test_dated_head(self):
        with patch.object(recovery, 'request', side_effect=[redirect(LATEST, TARGET), response(TARGET)]) as request, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(recovery.graph_preflight(LATEST, 2000), TARGET)
            self.assertEqual(request.call_args_list, [call(LATEST, 'HEAD'), call(TARGET, 'HEAD')])

    def test_direct_head(self):
        with patch.object(recovery, 'request', return_value=response(LATEST)) as request, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(recovery.graph_preflight(LATEST, 2000), LATEST)
            request.assert_called_once_with(LATEST, 'HEAD')

    def test_disallowed_origin(self):
        with patch.object(recovery, 'request', side_effect=redirect(LATEST, 'https://other.invalid/south-africa-260801.osm.pbf')) as request, contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
            recovery.graph_preflight(LATEST, 2000)
        request.assert_called_once_with(LATEST, 'HEAD')

    def test_second_redirect(self):
        with patch.object(recovery, 'request', side_effect=[redirect(LATEST, TARGET), redirect(TARGET, TARGET)]) as request, contextlib.redirect_stdout(io.StringIO()), self.assertRaises(urllib.error.HTTPError):
            recovery.graph_preflight(LATEST, 2000)
        self.assertEqual(request.call_count, 2)

    def test_size_cap(self):
        with patch.object(recovery, 'request', return_value=response(LATEST, '2001')) as request, contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, 'GRAPH_HEAD_SIZE'):
            recovery.graph_preflight(LATEST, 2000)
        request.assert_called_once_with(LATEST, 'HEAD')
