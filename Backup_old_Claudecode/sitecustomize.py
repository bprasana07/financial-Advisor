"""
sitecustomize.py
────────────────
Auto-executed by Python at startup because the project root is on PYTHONPATH.

Fixes SSL certificate verification on Windows Microsoft Store Python 3.13.
The MS Store Python does not use the Windows certificate store, causing:

    httpx.ConnectError: [SSL: CERTIFICATE_VERIFY_FAILED]

Fix: inject the Windows native cert store into Python's ssl module via
`truststore`, which is the official solution for this problem.
Falls back to certifi if truststore is unavailable.
"""

import os
import ssl


def _fix_ssl():
    # ── Get certifi CA bundle path (used by all strategies below) ──────────
    ca_bundle = None
    try:
        import certifi
        ca_bundle = certifi.where()
    except ImportError:
        pass

    # ── Strategy 1: truststore — injects Windows native certs into ssl ─────
    # Fixes OpenAI / httpx SSL errors on Windows MS Store Python
    try:
        import truststore
        truststore.inject_into_ssl()
    except Exception:
        pass

    # ── Strategy 2: certifi env vars for requests / urllib3 / httpx ────────
    if ca_bundle:
        os.environ.setdefault("SSL_CERT_FILE",      ca_bundle)
        os.environ.setdefault("REQUESTS_CA_BUNDLE", ca_bundle)

        # Strategy 3: CURL_CA_BUNDLE — fixes curl_cffi / libcurl (used by
        # yfinance 0.2+). libcurl has its own cert store and ignores Python's
        # ssl module entirely, but DOES respect this environment variable.
        os.environ.setdefault("CURL_CA_BUNDLE", ca_bundle)

        # Strategy 4: patch ssl.create_default_context as final fallback
        _orig = ssl.create_default_context

        def _patched(purpose=ssl.Purpose.SERVER_AUTH, *,
                     cafile=None, capath=None, cadata=None):
            if cafile is None and capath is None and cadata is None:
                cafile = ca_bundle
            return _orig(purpose, cafile=cafile, capath=capath, cadata=cadata)

        ssl.create_default_context = _patched


_fix_ssl()
