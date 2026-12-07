"""Reserving Stock - WG meal planner prototype (checkpoint 7 Dec).

Core rule R-01: the reserved amount of an item never exceeds its stock,
and stock never drops below 0. A meal is checked against the FREE stock
(stock minus active reservations), not against the full stock.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

DATA = Path(__file__).parent / "data"


class PlannerError(Exception):
    pass


class ForbiddenError(PlannerError):
    """AC-04: only the person who planned a meal may cancel or cook it."""


def _validate(stock, recipes):
    """Issue #2: reject negative stock (R-01) and recipe amounts of 0 or less."""
    for item, amount in stock.items():
        if int(amount) < 0:
            raise PlannerError(f"stock of {item} cannot be negative ({amount})")
    for recipe, need in recipes.items():
        for item, amount in need.items():
            if int(amount) <= 0:
                raise PlannerError(f"recipe {recipe}: amount of {item} must be > 0 ({amount})")


class Planner:
    def __init__(self, stock, recipes):
        _validate(stock, recipes)  # Issue #2
        self.stock = dict(stock)        # item -> amount in stock
        self.recipes = recipes          # recipe -> {item: needed amount}
        self.meals = {}                 # meal id -> {recipe, date, owner, need, reserved}
        self._next_id = 1
        self.units = {}                 # item -> unit (g or pcs), display only
        self.custom_recipes = {}        # recipes added in the app

    # --- loading / saving -------------------------------------------------
    @classmethod
    def load(cls, data_dir=DATA, state_file=None):
        data_dir = Path(data_dir)
        with open(data_dir / "stock.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        stock = {r["item"]: int(r["amount"]) for r in rows}
        recipes = json.loads((data_dir / "recipes.json").read_text())
        planner = cls(stock, recipes)
        planner.units = {r["item"]: r.get("unit", "g") for r in rows}
        if state_file and Path(state_file).exists():
            state = json.loads(Path(state_file).read_text())
            planner.stock = state["stock"]
            planner.meals = {int(k): v for k, v in state["meals"].items()}
            planner._next_id = state["next_id"]
            planner.recipes.update(state.get("custom_recipes", {}))
            planner.custom_recipes = state.get("custom_recipes", {})
        return planner

    def save(self, state_file):
        Path(state_file).write_text(json.dumps(
            {"stock": self.stock, "meals": self.meals, "next_id": self._next_id,
             "custom_recipes": self.custom_recipes},
            indent=2))

    # --- queries ----------------------------------------------------------
    def reserved(self, item):
        return sum(m["reserved"].get(item, 0) for m in self.meals.values())

    def free(self, item):
        return self.stock.get(item, 0) - self.reserved(item)

    def reserved_by(self, item):
        """Who has reserved how much of an item: {owner: amount}."""
        out = {}
        for m in self.meals.values():
            amount = m["reserved"].get(item, 0)
            if amount:
                who = m.get("owner") or "unknown"
                out[who] = out.get(who, 0) + amount
        return out

    def shopping_list(self):
        """Sum of all planned needs minus stock, only items that are short."""
        need = {}
        for m in self.meals.values():
            for item, amount in m["need"].items():
                need[item] = need.get(item, 0) + amount
        return {item: amount - self.stock.get(item, 0)
                for item, amount in need.items()
                if amount > self.stock.get(item, 0)}

    # --- use cases --------------------------------------------------------
    def add_purchase(self, item, amount):
        if amount <= 0:
            raise PlannerError("amount must be positive")
        self.stock[item] = self.stock.get(item, 0) + amount
        self._reallocate()

    def add_recipe(self, name, ingredients):
        """Add a recipe, e.g. add_recipe("omelette", {"egg": 3})."""
        name = name.strip().lower().replace(" ", "_")
        if not name:
            raise PlannerError("recipe name is missing")
        if name in self.recipes:
            raise PlannerError(f"recipe '{name}' already exists")
        clean = {i.strip().lower(): int(a) for i, a in ingredients.items() if i.strip()}
        if not clean or any(a <= 0 for a in clean.values()):
            raise PlannerError("every ingredient needs a positive amount")
        self.recipes[name] = clean
        self.custom_recipes[name] = clean
        return name

    def plan_meal(self, recipe, date, owner=None):
        """UC1: reserve the free part of every ingredient, report what is missing."""
        if recipe not in self.recipes:
            raise PlannerError(f"unknown recipe '{recipe}'")
        need = dict(self.recipes[recipe])
        reserved, missing = {}, {}
        for item, amount in need.items():
            take = min(amount, max(self.free(item), 0))
            reserved[item] = take
            if take < amount:
                missing[item] = amount - take
        meal_id = self._next_id
        self._next_id += 1
        self.meals[meal_id] = {"recipe": recipe, "date": date, "owner": owner,
                               "need": need, "reserved": reserved}
        return meal_id, missing

    def _reallocate(self):
        """Give freed or newly bought stock to meals that are still short,
        oldest planned meal first (Issue #1)."""
        for meal_id in sorted(self.meals):
            meal = self.meals[meal_id]
            for item, amount in meal["need"].items():
                short = amount - meal["reserved"].get(item, 0)
                if short > 0:
                    meal["reserved"][item] = meal["reserved"].get(item, 0) + min(short, max(self.free(item), 0))

    def _get_meal(self, meal_id):
        if meal_id not in self.meals:
            raise PlannerError(f"no planned meal with id {meal_id}")
        return self.meals[meal_id]

    def _check_owner(self, meal, user):
        owner = meal.get("owner")
        if owner and user != owner:
            raise ForbiddenError(f"this meal was planned by {owner}; only {owner} can change it")

    def cancel_meal(self, meal_id, user=None):
        """UC2a: release the reservation (AC-04: only the owner)."""
        self._check_owner(self._get_meal(meal_id), user)
        del self.meals[meal_id]
        self._reallocate()

    def cook_meal(self, meal_id, user=None):
        """UC2b: take the reserved amounts out of the stock (AC-04: only the owner)."""
        meal = self._get_meal(meal_id)
        self._check_owner(meal, user)
        for item, amount in meal["reserved"].items():
            self.stock[item] = max(self.stock.get(item, 0) - amount, 0)
        del self.meals[meal_id]

    def inventory(self):
        """UC3: rows of item, stock, reserved, free."""
        items = sorted(set(self.stock) | {i for m in self.meals.values() for i in m["need"]})
        return [(i, self.stock.get(i, 0), self.reserved(i), self.free(i)) for i in items]


# --- CLI ------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser(description="Reserving Stock - WG meal planner")
    p.add_argument("--state", default="state.json", help="state file (default: state.json)")
    p.add_argument("--data", default=str(DATA), help="folder with stock.csv and recipes.json")
    p.add_argument("--user", default=None, help="who you are (max, joao, sohrab); meals you plan belong to you")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="add a purchase to the stock")
    a.add_argument("item"); a.add_argument("amount", type=int)
    pl = sub.add_parser("plan", help="plan a meal and reserve ingredients")
    pl.add_argument("recipe"); pl.add_argument("date")
    c = sub.add_parser("cancel", help="cancel a planned meal"); c.add_argument("meal_id", type=int)
    k = sub.add_parser("cook", help="cook a planned meal"); k.add_argument("meal_id", type=int)
    sub.add_parser("list", help="show inventory, planned meals and shopping list")
    sub.add_parser("reset", help="delete the state file")
    args = p.parse_args(argv)

    if args.cmd == "reset":
        Path(args.state).unlink(missing_ok=True)
        print("State reset.")
        return 0

    try:
        planner = Planner.load(args.data, args.state)
        if args.cmd == "add":
            planner.add_purchase(args.item, args.amount)
            print(f"Added {args.amount} {args.item}.")
        elif args.cmd == "plan":
            meal_id, missing = planner.plan_meal(args.recipe, args.date, args.user)
            print(f"Planned meal #{meal_id}: {args.recipe} on {args.date}.")
            for item, amount in missing.items():
                print(f"WARNING: missing {amount} {item} (added to shopping list)")
        elif args.cmd == "cancel":
            planner.cancel_meal(args.meal_id, args.user)
            print(f"Cancelled meal #{args.meal_id}, reservation released.")
        elif args.cmd == "cook":
            planner.cook_meal(args.meal_id, args.user)
            print(f"Cooked meal #{args.meal_id}, stock reduced.")
        elif args.cmd == "list":
            print(f"{'item':<10}{'stock':>7}{'reserved':>10}{'free':>7}")
            for item, stock, res, free in planner.inventory():
                print(f"{item:<10}{stock:>7}{res:>10}{free:>7}")
            print("\nPlanned meals:")
            for mid, m in sorted(planner.meals.items()):
                owner = f" (by {m['owner']})" if m.get('owner') else ''
                print(f"  #{mid} {m['recipe']} on {m['date']}{owner}")
            print("\nShopping list:")
            for item, amount in planner.shopping_list().items():
                print(f"  {item}: {amount}")
    except PlannerError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    planner.save(args.state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
