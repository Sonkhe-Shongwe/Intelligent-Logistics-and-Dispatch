import re


def http_failure(response):
    """Bounded, non-echoing response classification; status survives body failure."""
    status = response.status
    retry = response.getheader('Retry-After', '') or ''
    result = {'http_status': status, 'retry_after_seconds': int(retry) if re.fullmatch(r'[0-9]{1,6}', retry) else None, 'error_kind': {400:'QUERY_REJECTED', 403:'FORBIDDEN', 406:'NOT_ACCEPTABLE', 429:'RATE_LIMIT', 504:'RESOURCE_OR_GATEWAY_TIMEOUT'}.get(status, 'OTHER_HTTP_FAILURE'), 'body_hint':'UNAVAILABLE', 'query_error_line':None}
    try:
        if (response.getheader('Content-Encoding', 'identity') or 'identity').lower() != 'identity':
            return result
        sample = response.read(4096).decode('utf-8', errors='replace').lower()
        if 'parse error' in sample or 'static error' in sample:
            result['body_hint'] = 'QUERY_PARSE_OR_STATIC_ERROR'
            line = re.search(r'\bline\s+([0-9]{1,6})\b', sample)
            if line:
                result['query_error_line'] = int(line.group(1))
        elif 'out of memory' in sample or 'run out of memory' in sample:
            result['body_hint'] = 'MEMORY_LIMIT'
        elif 'timed out' in sample or 'timeout' in sample:
            result['body_hint'] = 'TIMEOUT'
        elif 'rate limit' in sample or 'too many requests' in sample:
            result['body_hint'] = 'RATE_LIMIT'
        else:
            result['body_hint'] = 'UNCLASSIFIED'
    except (OSError, ValueError):
        pass
    return result
