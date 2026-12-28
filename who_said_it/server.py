"""Let any agent play the desk over HTTP: GET a round, POST the changes. Session names look like accept-hidden-1-mymodel."""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .desk import Session

SESSIONS: dict[str, Session] = {}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args) -> None:
        pass

    def _session(self) -> tuple[str, Session]:
        name = Path(self.path).name
        if name not in SESSIONS:
            method, noise, seed, _ = name.split("-", 3)
            SESSIONS[name] = Session(method, noise, seed)
        return name, SESSIONS[name]

    def _reply(self, body: dict, code: int = 200) -> None:
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(body).replace('{"reason"', '\n{"reason"').encode())

    def do_GET(self) -> None:
        try:
            self._reply(self._session()[1].view())
        except ValueError:
            self._reply({"error": "use /method-noise-seed-name"}, 404)

    def do_POST(self) -> None:
        try:
            name, s = self._session()
            changes = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        except ValueError:
            return self._reply({"error": "bad address or bad JSON"}, 400)
        reply = s.propose(changes)
        Path("results").mkdir(exist_ok=True)
        Path(f"results/{name}.json").write_text(json.dumps({"sid": name, "log": s.log, "merged": s.merged, "memory": s.memory}))
        self._reply(reply)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
    print(f"http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
