"""Offline policy for one Geofabrik latest-to-dated South Africa redirect."""
import datetime
import re
from urllib.parse import urljoin, urlsplit

LATEST = 'https://download.geofabrik.de/africa/south-africa-latest.osm.pbf'


def dated_target(source, status, location):
    if source != LATEST or status not in (301, 302, 303, 307, 308):
        raise ValueError('REDIRECT_SOURCE_OR_STATUS')
    if not isinstance(location, str) or not location or len(location) > 512:
        raise ValueError('REDIRECT_LOCATION')
    if '?' in location or '#' in location or any(ord(c) < 33 or ord(c) > 126 for c in location) or '\\' in location:
        raise ValueError('REDIRECT_LOCATION')
    dest = urljoin(source, location)
    parts = urlsplit(dest)
    if parts.scheme != 'https' or parts.netloc != 'download.geofabrik.de' or parts.query or parts.fragment or '?' in dest or '#' in dest:
        raise ValueError('REDIRECT_ORIGIN')
    match = re.fullmatch(r'/africa/(?:south-africa/)?south-africa-(\d{6})\.osm\.pbf', parts.path)
    if not match:
        raise ValueError('REDIRECT_PATH')
    try:
        date = datetime.datetime.strptime('20' + match[1], '%Y%m%d').date()
    except ValueError:
        raise ValueError('REDIRECT_DATE') from None
    if date > datetime.datetime.now(datetime.timezone.utc).date():
        raise ValueError('REDIRECT_DATE')
    return dest
