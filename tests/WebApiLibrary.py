"""Robot Framework keywords that drive the web UI's JSON API (app.py)."""
import json
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app  # noqa: E402


class WebApiLibrary:
    ROBOT_LIBRARY_SCOPE = "SUITE"

    def __init__(self):
        self.server = None
        self.last = None
        self.token = ""

    def start_web_app(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.server = app.serve(0, state_file=Path(self._tmp.name) / "state.json")
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop_web_app(self):
        self.server.shutdown()
        self.server.server_close()
        self._tmp.cleanup()

    def _request(self, path, body=None, token=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json",
                                              "X-Token": self.token if token is None else token})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def _call(self, path, body=None):
        self.last = self._request(path, body)
        return self.last[1]

    def log_in_as(self, user, pin):
        """Log in, e.g. ``Log In As  max  1111``. Wrong PIN leaves you logged out."""
        body = self._call("/api/login", {"user": user, "pin": pin})
        self.token = body.get("token", "")

    def log_out(self):
        self._call("/api/logout", {})
        self.token = ""

    def reset_demo(self):
        """Test fixture: fresh demo state (deletes the state file directly), logged in as Max."""
        (Path(self._tmp.name) / "state.json").unlink(missing_ok=True)
        self.log_in_as("max", "1111")

    def reset_demo_in_ui(self):
        """Click "Reset demo" as the person who is logged in now."""
        return self._call("/api/reset", {})

    def start_page_should_show_the_planner(self):
        with urllib.request.urlopen(self.base + "/") as r:
            html = r.read().decode()
        if "Reserving Stock" not in html or "Plan a meal" not in html:
            raise AssertionError("start page does not show the planner UI")

    def plan_meal_in_ui(self, recipe, date="2026-12-08"):
        return self._call("/api/plan", {"recipe": recipe, "date": date})

    def cancel_meal_in_ui(self, meal_id):
        self._call("/api/cancel", {"id": int(meal_id)})

    def cook_meal_in_ui(self, meal_id):
        self._call("/api/cook", {"id": int(meal_id)})

    def missing_should_be(self, item, expected):
        _eq(f"missing {item}", self.last[1].get("missing", {}).get(item, 0), expected)

    def ui_reserved_should_be(self, item, expected):
        row = next(r for r in self._call("/api/state")["inventory"] if r["item"] == item)
        _eq(f"reserved {item}", row["reserved"], expected)

    def ui_stock_should_be(self, item, expected):
        row = next(r for r in self._call("/api/state")["inventory"] if r["item"] == item)
        _eq(f"stock {item}", row["stock"], expected)

    def ui_shopping_list_should_show(self, item, expected):
        shop = {s["item"]: s["amount"] for s in self._call("/api/state")["shopping"]}
        _eq(f"shopping list {item}", shop.get(item, 0), expected)

    def last_request_should_be_rejected(self, status=400):
        if self.last[0] != int(status):
            raise AssertionError(f"expected HTTP {status}, got {self.last[0]}: {self.last[1]}")

    def last_request_should_succeed(self):
        if self.last[0] != 200:
            raise AssertionError(f"expected HTTP 200, got {self.last[0]}: {self.last[1]}")

    def meal_should_belong_to(self, meal_id, owner):
        meal = next(m for m in self._call("/api/state")["meals"] if m["id"] == int(meal_id))
        if meal["owner"] != owner:
            raise AssertionError(f"meal {meal_id} belongs to {meal['owner']}, not {owner}")

    def meal_should_exist(self, meal_id):
        if not any(m["id"] == int(meal_id) for m in self._call("/api/state")["meals"]):
            raise AssertionError(f"meal {meal_id} is gone")

    def meal_should_not_exist(self, meal_id):
        if any(m["id"] == int(meal_id) for m in self._call("/api/state")["meals"]):
            raise AssertionError(f"meal {meal_id} still exists")

    def ui_reserved_by_should_be(self, item, user_name, expected):
        row = next(r for r in self._call("/api/state")["inventory"] if r["item"] == item)
        got = {b["user"]: b["amount"] for b in row["by"]}.get(user_name, 0)
        _eq(f"reserved {item} by {user_name}", got, expected)

    def add_recipe_in_ui(self, name, **ingredients):
        return self._call("/api/recipe", {"name": name, "ingredients":
                          [{"item": k, "amount": int(v)} for k, v in ingredients.items()]})

    def add_purchase_in_ui(self, item, amount):
        self._call("/api/add", {"item": item, "amount": int(amount)})

    # --- TC-13: several flatmates at the same time -------------------------------
    def flatmates_plan_meals_at_the_same_time(self, recipe, meals_per_person=5):
        """Max, João and Sohrab each log in and send ``meals_per_person`` plan requests.
        All requests are started together (threads + barrier), so they really overlap."""
        logins = {"max": "1111", "joao": "2222", "sohrab": "3333"}
        tokens = {u: self._request("/api/login", {"user": u, "pin": p})[1]["token"]
                  for u, p in logins.items()}
        jobs = [t for t in tokens.values() for _ in range(int(meals_per_person))]
        barrier = threading.Barrier(len(jobs))
        results = [None] * len(jobs)

        def worker(i, token):
            barrier.wait()
            try:
                results[i] = self._request("/api/plan", {"recipe": recipe, "date": "2026-12-16"}, token)
            except Exception as e:  # connection errors count as failed requests
                results[i] = ("error", repr(e))

        threads = [threading.Thread(target=worker, args=(i, t)) for i, t in enumerate(jobs)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(15)
        failed = [r for r in results if r is None or r[0] != 200]
        if failed:
            raise AssertionError(f"{len(failed)} of {len(jobs)} parallel requests failed: {failed[:3]}")
        return len(jobs)

    def number_of_planned_meals_should_be(self, expected):
        meals = self._call("/api/state")["meals"]
        ids = [m["id"] for m in meals]
        if len(set(ids)) != len(ids):
            raise AssertionError(f"duplicate meal ids: {ids}")
        _eq("planned meals", len(meals), expected)

    def rule_r01_should_hold_for_every_item(self):
        """R-01: reserved <= stock and free >= 0 for every item."""
        for row in self._call("/api/state")["inventory"]:
            if row["reserved"] > row["stock"] or row["free"] < 0 or row["stock"] < 0:
                raise AssertionError(f"R-01 broken for {row['item']}: {row}")

    # --- TC-14: response time ----------------------------------------------------
    def every_api_call_should_answer_within(self, seconds=2.0, repeats=20):
        """Time state, plan, cancel and cook ``repeats`` times each; the slowest must be < ``seconds``."""
        limit, slowest = float(seconds), (0.0, "")
        def timed(label, path, body=None):
            nonlocal slowest
            start = time.perf_counter()
            status, answer = self._request(path, body)
            took = time.perf_counter() - start
            if status != 200:
                raise AssertionError(f"{label} failed: HTTP {status} {answer}")
            slowest = max(slowest, (took, label))
            return answer
        for _ in range(int(repeats)):
            timed("state", "/api/state")
            meal = timed("plan", "/api/plan", {"recipe": "pasta_pesto", "date": "2026-12-16"})
            meal_id = max(m["id"] for m in meal["meals"])
            timed("cancel", "/api/cancel", {"id": meal_id})
            meal = timed("plan", "/api/plan", {"recipe": "tomato_rice", "date": "2026-12-16"})
            timed("cook", "/api/cook", {"id": max(m["id"] for m in meal["meals"])})
            timed("add", "/api/add", {"item": "tomato", "amount": 4})
        print(f"*INFO* slowest call: {slowest[1]} {slowest[0] * 1000:.0f} ms (limit {limit * 1000:.0f} ms)")
        if slowest[0] >= limit:
            raise AssertionError(f"{slowest[1]} took {slowest[0]:.2f} s, limit {limit} s")


def _eq(label, actual, expected):
    if int(actual) != int(expected):
        raise AssertionError(f"{label}: expected {expected}, got {actual}")
