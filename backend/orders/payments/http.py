"""Tiny HTTP helper for gateways (standard library only, so tests can patch one function)."""

import json
import urllib.error
import urllib.parse
import urllib.request

from .base import GatewayError


def post_form(url, data, timeout=15):
    """POST `data` as application/x-www-form-urlencoded and return the decoded JSON body.

    Certificates are always verified. Any network, HTTP or JSON problem becomes GatewayError.
    """
    return _post(url, urllib.parse.urlencode(data).encode(), "application/x-www-form-urlencoded", timeout)


def post_json(url, data, timeout=15, headers=None):
    """Same as post_form, but the request body is JSON. `headers` adds extra request headers."""
    return _post(url, json.dumps(data).encode(), "application/json", timeout, headers)


def _post(url, body, content_type, timeout, headers=None):
    request = urllib.request.Request(url, data=body, method="POST")
    request.add_header("Content-Type", content_type)
    for name, value in (headers or {}).items():
        request.add_header(name, value)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        raise GatewayError(f"Request to {url} failed: {exc}") from exc
