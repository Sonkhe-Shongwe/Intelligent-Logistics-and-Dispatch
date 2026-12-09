"""Safe fixed-category transport diagnostics; no network I/O in this module."""
import errno
import socket
import ssl
import urllib.error


def classify(exc):
    if isinstance(exc, urllib.error.HTTPError):
        return {"category": "HTTP", "status": exc.code}
    reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
    if isinstance(reason, ssl.SSLCertVerificationError):
        return {"category": "TLS_CERTIFICATE", "verify_code": reason.verify_code}
    if isinstance(reason, ssl.SSLError):
        return {"category": "TLS", "errno": reason.errno}
    if isinstance(reason, socket.gaierror):
        return {"category": "DNS", "errno": reason.errno}
    if isinstance(reason, TimeoutError):
        return {"category": "TIMEOUT"}
    if isinstance(reason, OSError):
        categories = {
            errno.ECONNREFUSED: "CONNECTION_REFUSED",
            errno.ECONNRESET: "CONNECTION_RESET",
            errno.ENETUNREACH: "NETWORK_UNREACHABLE",
            errno.EHOSTUNREACH: "HOST_UNREACHABLE",
            errno.ETIMEDOUT: "TIMEOUT",
            errno.EPIPE: "BROKEN_PIPE",
        }
        return {"category": categories.get(reason.errno, "OS_ERROR"), "errno": reason.errno}
    return {"category": "UNCLASSIFIED_TRANSPORT"}
