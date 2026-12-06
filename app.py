"""Reserving Stock - web UI.

Start with:  python app.py
Then open:   http://localhost:8000  (the browser opens automatically)

Uses only the Python standard library. The UI calls a small JSON API;
all rules (R-01, AC-01..03) stay in planner.py.
"""
import json
import sys
import threading
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

from planner import Planner, PlannerError, DATA

ROOT = Path(__file__).parent
STATE = ROOT / "state.json"


def snapshot(planner):
    return {
        "inventory": [{"item": i, "unit": planner.units.get(i, "g"), "stock": s,
                       "reserved": r, "free": f}
                      for i, s, r, f in planner.inventory()],
        "meals": [{"id": mid, "recipe": m["recipe"], "date": m["date"],
                   "need": m["need"], "reserved": m["reserved"],
                   "missing": {k: v - m["reserved"].get(k, 0)
                               for k, v in m["need"].items() if v > m["reserved"].get(k, 0)}}
                  for mid, m in sorted(planner.meals.items())],
        "shopping": [{"item": i, "unit": planner.units.get(i, "g"), "amount": a}
                     for i, a in sorted(planner.shopping_list().items())],
        "recipes": planner.recipes,
    }


def make_handler(state_file, data_dir):
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, (ROOT / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/state":
                with lock:
                    self._send(200, snapshot(Planner.load(data_dir, state_file)))
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "invalid JSON"})
            with lock:
                if self.path == "/api/reset":
                    Path(state_file).unlink(missing_ok=True)
                    return self._send(200, {"message": "Reset to the data in stock.csv.",
                                            **snapshot(Planner.load(data_dir, state_file))})
                planner = Planner.load(data_dir, state_file)
                try:
                    if self.path == "/api/plan":
                        meal_id, missing = planner.plan_meal(str(body.get("recipe", "")),
                                                             str(body.get("date", "")))
                        result = {"message": f"Meal #{meal_id} planned.", "missing": missing}
                    elif self.path == "/api/cancel":
                        planner.cancel_meal(int(body.get("id", 0)))
                        result = {"message": "Meal cancelled, reservation released."}
                    elif self.path == "/api/cook":
                        planner.cook_meal(int(body.get("id", 0)))
                        result = {"message": "Meal cooked, stock reduced."}
                    elif self.path == "/api/add":
                        planner.add_purchase(str(body.get("item", "")).strip().lower(),
                                             int(body.get("amount", 0)))
                        result = {"message": "Purchase added."}
                    else:
                        return self._send(404, {"error": "not found"})
                except (PlannerError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
                planner.save(state_file)
                self._send(200, {**result, **snapshot(planner)})

    return Handler


def serve(port=8000, state_file=STATE, data_dir=DATA):
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(state_file, data_dir))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = serve(port)
    url = f"http://localhost:{port}"
    print(f"Reserving Stock is running at {url}  (stop with Ctrl+C)")
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
