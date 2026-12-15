"""Vercel entry point: serves the Django WSGI app as one Python Function.

vercel.json rewrites every request to /api/index?__path=/<original path>.
This wrapper puts the original path back before Django routes it.
"""

import os
import sys
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from config.wsgi import application as django_application  # noqa: E402


def app(environ, start_response):
    pairs = parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True)
    original = [value for key, value in pairs if key == "__path"]
    if original:
        path = "/" + unquote(original[0]).lstrip("/")
        environ["PATH_INFO"] = path
        environ["QUERY_STRING"] = urlencode(
            [(key, value) for key, value in pairs if key != "__path"]
        )
    return django_application(environ, start_response)


# Vercel's Django preset loads `application`; plain Python loads `app`.
application = app
