"""Robot Framework keywords that drive the web UI's JSON API (app.py)."""
import json
import sys
import tempfile
import threading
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

    def start_web_app(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.server = app.serve(0, state_file=Path(self._tmp.name) / "state.json")
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop_web_app(self):
        self.server.shutdown()
        self.server.server_close()
        self._tmp.cleanup()

    def _call(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                self.last = (r.status, json.loads(r.read()))
        except urllib.error.HTTPError as e:
            self.last = (e.code, json.loads(e.read()))
        return self.last[1]

    def reset_demo(self):
        self._call("/api/reset", {})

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

    def last_request_should_be_rejected(self):
        if self.last[0] != 400:
            raise AssertionError(f"expected HTTP 400, got {self.last[0]}")


def _eq(label, actual, expected):
    if int(actual) != int(expected):
        raise AssertionError(f"{label}: expected {expected}, got {actual}")
