"""Local-only training lab server: python -m robotriage.training_server."""
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import json
import tempfile
from urllib.parse import urlsplit

from .simulate import generate
from .training import TEMPLATES, make_scenario, incident_scenarios, run, compare

MAX_BODY = 200_000


def catalogue(log=None):
    entries = [make_scenario(t) for t in TEMPLATES]
    if log:
        incidents = incident_scenarios(log)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.log"
            path.write_text("\n".join(generate(datetime(2026, 10, 19), days=7, seed=7)), encoding="utf-8")
            incidents = incident_scenarios(path)
    entries.extend(make_scenario(m["template"], m["origin"]) for m in incidents[:12])
    return {s.manifest()["scenario_id"]: s for s in entries}


def handler(scenarios, page):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, data, kind="application/json; charset=utf-8"):
            body = json.dumps(data, allow_nan=False).encode() if kind.startswith("application/json") else data
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def valid_host(self):
            port = self.server.server_port
            return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

        def do_GET(self):
            if not self.valid_host():
                return self.reply(403, {"error": "Local host required"})
            route = urlsplit(self.path).path
            if route == "/":
                self.reply(200, page, "text/html; charset=utf-8")
            elif route == "/api/scenarios":
                self.reply(200, [x.manifest() for x in scenarios.values()])
            else:
                self.reply(404, {"error": "Not found"})

        def do_POST(self):
            if not self.valid_host():
                return self.reply(403, {"error": "Local host required"})
            origin = self.headers.get("Origin")
            if origin and origin != f"http://{self.headers.get('Host')}":
                return self.reply(403, {"error": "Cross-origin request rejected"})
            if self.headers.get_content_type() != "application/json":
                return self.reply(415, {"error": "JSON required"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    return self.reply(413, {"error": "Body size rejected"})
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError("JSON object required")
                route = urlsplit(self.path).path
                if route == "/api/run":
                    scenario = scenarios.get(payload.get("scenario_id"))
                    if not scenario:
                        raise ValueError("Unknown scenario")
                    result = run(scenario, payload.get("commands"))
                elif route == "/api/compare":
                    result = compare(payload.get("baseline"), payload.get("candidate"))
                else:
                    return self.reply(404, {"error": "Not found"})
                self.reply(200, result)
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                self.reply(400, {"error": str(exc)})
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--log", help="Optional local alarm log to create abstract exercises")
    args = parser.parse_args()
    page = Path(__file__).resolve().parent.parent / "docs" / "training.html"
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler(catalogue(args.log), page.read_bytes())) as server:
        print(f"RoboTriage simulation lab: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
