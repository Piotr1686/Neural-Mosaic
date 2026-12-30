"""
src/net.py
----------
HTTPS sessions that trust the certificates installed in the system.

Antivirus programs that scan HTTPS (AVG, Avast, Kaspersky...) and company
proxies replace site certificates with their own and add their authority to the
Windows store. ``requests`` reads only its bundled list, so it refuses every
such connection. Here both lists count; certificates are still verified.
"""
import ssl

import requests
from requests.adapters import HTTPAdapter


class SystemCertAdapter(HTTPAdapter):
    """Adds the system's certificate store to the list bundled with requests."""

    def init_poolmanager(self, *args, **kwargs):
        kwargs["ssl_context"] = ssl.create_default_context()
        super().init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, proxy, **kwargs):
        kwargs["ssl_context"] = ssl.create_default_context()
        return super().proxy_manager_for(proxy, **kwargs)


def new_session() -> requests.Session:
    """A requests session for all downloads of the program."""
    session = requests.Session()
    session.mount("https://", SystemCertAdapter())
    return session
