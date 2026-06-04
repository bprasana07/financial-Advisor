"""
_ssl_fix.py
───────────
Import this at the top of any tool that makes HTTPS requests.
Fixes SSL certificate verification on Windows Microsoft Store Python,
where the bundled Python does not trust the Windows certificate store.

Usage:
    import _ssl_fix  # noqa — must be first import before requests/httpx
"""
import os
import ssl

# ── truststore: inject Windows native cert store into Python ssl ────────────
try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

# ── certifi fallback: point ssl and requests at certifi's CA bundle ─────────
try:
    import certifi
    _ca = certifi.where()
    os.environ.setdefault("SSL_CERT_FILE",      _ca)
    os.environ.setdefault("REQUESTS_CA_BUNDLE", _ca)
    os.environ.setdefault("CURL_CA_BUNDLE",     _ca)

    _orig_ctx = ssl.create_default_context

    def _patched_ctx(purpose=ssl.Purpose.SERVER_AUTH, *,
                     cafile=None, capath=None, cadata=None):
        if cafile is None and capath is None and cadata is None:
            cafile = _ca
        return _orig_ctx(purpose, cafile=cafile, capath=capath, cadata=cadata)

    ssl.create_default_context = _patched_ctx
except Exception:
    pass
