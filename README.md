# Reserving Stock - WG meal planner (prototype)

Flatmates plan meals and reserve shared ingredients. Rule **R-01**: the reserved
amount of an item never exceeds the stock, and stock never drops below 0.
Every meal is checked against the *free* stock (stock minus active reservations).
What cannot be reserved goes on the shopping list.

Team WIMBIT25A: João (build, AI log), Sohrab (requirements, documentation), Max (tests, README).

![Web UI](docs/screenshot.png)

## Start the web app (Python 3.10+, no extra packages)

**Windows:** double-click `start.bat`.
**Any system:** run

```bash
python app.py
```

The browser opens http://localhost:8000. Stop the app with `Ctrl+C`.
In GitHub Codespaces, run the same command and click **Open in Browser** when the port 8000 pop-up appears.

### Log in

First choose who you are and enter your PIN. These are synthetic test users
(`data/users.json`), not real accounts:

| Person | PIN |
|--------|-----|
| Max | 1111 |
| João | 2222 |
| Sohrab | 3333 |

### What you can do

- Plan a meal (UC1). The meal belongs to you.
- Cook or cancel **your own** meals (UC2). Meals of others show a lock and their name
  (AC-04); the server answers HTTP 403 if someone tries anyway.
- See the inventory with stock / reserved / free and **who reserved what** (UC3).
- Add purchases. New stock goes first to meals that are still short.
- Add new recipes for the whole WG.
- See the shopping list.

**Reset demo** (demo only) goes back to `data/stock.csv`. It is blocked (HTTP 403) while other people have planned meals, so nobody can delete someone else's plan (AC-04, finding F-5).
The stock is shared by the whole WG. Logins are kept in memory, so restarting the app logs everyone out.

## Command line (same logic)

```bash
python planner.py --user max plan pasta_bake 2026-12-08   # UC1 plan a meal as Max
python planner.py --user joao cancel 1          # -> ERROR: only max can change it (AC-04)
python planner.py plan pasta_bake 2026-12-08    # without --user: meal has no owner
python planner.py plan pasta_pesto 2026-12-09   # -> WARNING: missing 300 pasta
python planner.py list                          # inventory, planned meals, shopping list
python planner.py cancel 1                      # UC2 cancel (release reservation)
python planner.py cook 2                        # UC2 cook (reduce stock)
python planner.py add pasta 300                 # add a purchase
python planner.py reset                         # start again from data/stock.csv
```

Web app and command line share the state file `state.json` and the rules in `planner.py`.
Synthetic data: `data/stock.csv`, `data/recipes.json`.

## Project structure

| File | Purpose |
|------|---------|
| `planner.py` | Rules and use cases (R-01, UC1-UC3), plus the command line |
| `app.py` | Small web server (standard library only) with a JSON API |
| `web/index.html` | The user interface |
| `tests/reserving_stock.robot` | Acceptance tests on the planner logic |
| `tests/boundary_values.robot` | Lecture 4: equivalence classes and boundary values (weak robust matrix) |
| `tests/web_ui.robot` | The same criteria checked through the web app's API |
| `tests/concurrency_timing.robot` | TC-13 several flatmates at the same time, TC-14 response time below 2 s |
| `.github/workflows/robot.yml` | Runs all Robot tests on every push |

## Tests (Robot Framework)

```bash
pip install -r requirements.txt
robot --outputdir results tests/
```

Open `results/log.html` for the detailed log (39 tests: 10 acceptance tests and 12 boundary-value tests on the logic, 14 through the web app, 3 for concurrency and response time). Tests are tagged with their acceptance
criterion (AC-01 to AC-04), rule (R-01) and open test case (TC-13, TC-14). AC-01 is data driven (test template).

## Acceptance criteria

| ID | Criterion |
|----|-----------|
| AC-01 | 500 g pasta in stock, two meals need 400 g each: 500 g reserved, 300 g on the shopping list |
| AC-02 | A planned meal is cancelled: its reservation is released and the list updates |
| AC-03 | A meal is cooked: stock is reduced and never negative |
| AC-04 | A meal belongs to the person who planned it. Only that person can cancel or cook it; others get "forbidden" (HTTP 403), without login HTTP 401 |
