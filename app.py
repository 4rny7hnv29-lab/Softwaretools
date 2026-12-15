"""Reserving Stock - web UI.

Start with:  python app.py
Then open:   http://localhost:8000  (the browser opens automatically)

Uses only the Python standard library. The UI calls a small JSON API;
all rules (R-01, AC-01..04) stay in planner.py.

Login (synthetic test users, see data/users.json): Max 1111, João 2222, Sohrab 3333.
A meal belongs to the person who planned it. Only that person can cancel or
cook it; anyone else gets HTTP 403 (AC-04). Without login: HTTP 401.
"""
import json
import secrets
import sys
import threading
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path

from planner import Planner, PlannerError, ForbiddenError, DATA

ROOT = Path(__file__).parent
STATE = ROOT / "state.json"


def load_users(data_dir):
    return json.loads((Path(data_dir) / "users.json").read_text(encoding="utf-8"))


def snapshot(planner, users=None, me=None):
    users = users or {}
    name = lambda uid: users.get(uid, {}).get("name", uid or "unknown")
    return {
        "me": me and {"id": me, "name": name(me)},
        "users": [{"id": uid, "name": u["name"]} for uid, u in users.items()],
        "inventory": [{"item": i, "unit": planner.units.get(i, "g"), "stock": s,
                       "reserved": r, "free": f,
                       "by": [{"user": name(u), "amount": a}
                              for u, a in sorted(planner.reserved_by(i).items())]}
                      for i, s, r, f in planner.inventory()],
        "meals": [{"id": mid, "recipe": m["recipe"], "date": m["date"],
                   "owner": m.get("owner"), "owner_name": name(m.get("owner")),
                   "mine": bool(me) and m.get("owner") == me,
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
    users = load_users(data_dir)
    sessions = {}  # token -> user id (in memory: restarting the app logs everyone out)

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

        def _me(self):
            return sessions.get(self.headers.get("X-Token", ""))

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, (ROOT / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/state":
                with lock:
                    self._send(200, snapshot(Planner.load(data_dir, state_file), users, self._me()))
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "invalid JSON"})
            with lock:
                if self.path == "/api/login":
                    uid = str(body.get("user", ""))
                    if uid not in users or str(body.get("pin", "")) != users[uid]["pin"]:
                        return self._send(401, {"error": "wrong person or PIN"})
                    token = secrets.token_hex(16)
                    sessions[token] = uid
                    return self._send(200, {"token": token, "message": f"Hello {users[uid]['name']}!",
                                            **snapshot(Planner.load(data_dir, state_file), users, uid)})
                if self.path == "/api/logout":
                    sessions.pop(self.headers.get("X-Token", ""), None)
                    return self._send(200, {"message": "Logged out."})
                me = self._me()
                if me is None:
                    return self._send(401, {"error": "please log in first"})
                if self.path == "/api/reset":
                    # Finding F-5 (Lecture 5): reset must not delete other people's meals (AC-04)
                    others = sorted({m.get("owner") for m in Planner.load(data_dir, state_file).meals.values()
                                     if m.get("owner") and m.get("owner") != me})
                    if others:
                        names = ", ".join(users.get(o, {}).get("name", o) for o in others)
                        return self._send(403, {"error": f"Reset is blocked: there are meals planned by {names}. "
                                                         "Only they can cancel them."})
                    Path(state_file).unlink(missing_ok=True)
                    return self._send(200, {"message": "Reset to the data in stock.csv.",
                                            **snapshot(Planner.load(data_dir, state_file), users, me)})
                planner = Planner.load(data_dir, state_file)
                try:
                    if self.path == "/api/plan":
                        meal_id, missing = planner.plan_meal(str(body.get("recipe", "")),
                                                             str(body.get("date", "")), me)
                        result = {"message": f"Meal #{meal_id} planned.", "missing": missing}
                    elif self.path == "/api/cancel":
                        planner.cancel_meal(int(body.get("id", 0)), me)
                        result = {"message": "Meal cancelled, reservation released."}
                    elif self.path == "/api/cook":
                        planner.cook_meal(int(body.get("id", 0)), me)
                        result = {"message": "Meal cooked, stock reduced."}
                    elif self.path == "/api/add":
                        planner.add_purchase(str(body.get("item", "")).strip().lower(),
                                             int(body.get("amount", 0)))
                        result = {"message": "Purchase added."}
                    elif self.path == "/api/recipe":
                        ingredients = {str(r.get("item", "")): int(r.get("amount", 0))
                                       for r in body.get("ingredients", [])}
                        name = planner.add_recipe(str(body.get("name", "")), ingredients)
                        result = {"message": f"Recipe '{name}' added."}
                    else:
                        return self._send(404, {"error": "not found"})
                except ForbiddenError as e:
                    return self._send(403, {"error": str(e)})
                except (PlannerError, ValueError) as e:
                    return self._send(400, {"error": str(e)})
                planner.save(state_file)
                self._send(200, {**result, **snapshot(planner, users, me)})

    return Handler


class Server(ThreadingHTTPServer):
    # Finding F-6 (TC-13): the default listen queue holds only 5 connections, so when
    # several flatmates click at the same moment some requests were reset by the OS.
    request_queue_size = 64


def serve(port=8000, state_file=STATE, data_dir=DATA):
    return Server(("127.0.0.1", port), make_handler(state_file, data_dir))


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
