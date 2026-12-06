"""Robot Framework keyword library that drives the Planner directly."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from planner import Planner, PlannerError  # noqa: E402


class PlannerLibrary:
    ROBOT_LIBRARY_SCOPE = "TEST"

    def __init__(self):
        self.planner = None
        self.meal_ids = []

    def stock_is(self, **items):
        """Start with exactly this stock, e.g. ``Stock Is  pasta=500``."""
        recipes = Planner.load().recipes
        self.planner = Planner({k: int(v) for k, v in items.items()}, recipes)

    def plan_meal(self, recipe, date="2026-12-07"):
        meal_id, missing = self.planner.plan_meal(recipe, date)
        self.meal_ids.append(meal_id)
        return missing

    def cancel_meal_number(self, n):
        self.planner.cancel_meal(self.meal_ids[int(n) - 1])

    def cook_meal_number(self, n):
        self.planner.cook_meal(self.meal_ids[int(n) - 1])

    def add_purchase(self, item, amount):
        self.planner.add_purchase(item, int(amount))

    def reserved_should_be(self, item, expected):
        _check("reserved " + item, self.planner.reserved(item), expected)

    def stock_should_be(self, item, expected):
        _check("stock " + item, self.planner.stock.get(item, 0), expected)

    def shopping_list_should_show(self, item, expected):
        _check("shopping list " + item, self.planner.shopping_list().get(item, 0), expected)

    def reserved_should_never_exceed_stock(self):
        for item, stock, reserved, free in self.planner.inventory():
            if reserved > stock or stock < 0:
                raise AssertionError(f"R-01 violated for {item}: stock {stock}, reserved {reserved}")

    def cancelling_unknown_meal_should_fail(self, meal_id):
        try:
            self.planner.cancel_meal(int(meal_id))
        except PlannerError:
            return
        raise AssertionError("cancelling an unknown meal did not fail")


def _check(label, actual, expected):
    if int(actual) != int(expected):
        raise AssertionError(f"{label}: expected {expected}, got {actual}")
