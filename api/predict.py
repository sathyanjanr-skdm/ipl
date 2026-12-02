import json
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _core import predict, send_json  # noqa: E402


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return send_json(self, 400, {"error": "Request body must be valid JSON."})

        result, errors = predict(payload)
        if errors:
            return send_json(self, 422, {"errors": errors})
        send_json(self, 200, result)
