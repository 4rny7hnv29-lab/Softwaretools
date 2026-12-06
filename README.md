# Reserving Stock - WG meal planner (prototype)

Flatmates plan meals and reserve shared ingredients. Rule **R-01**: the reserved
amount of an item never exceeds the stock, and stock never drops below 0.
Every meal is checked against the *free* stock (stock minus active reservations).
What cannot be reserved goes on the shopping list.

Team WIMBIT25A: João (build, AI log), Sohrab (requirements, documentation), Max (tests, README).

## Run (Python 3.10+)

```bash
python planner.py list                          # inventory, planned meals, shopping list
python planner.py plan pasta_bake 2026-12-08    # UC1 plan a meal (reserve)
python planner.py plan pasta_pesto 2026-12-09   # -> WARNING: missing 300 pasta
python planner.py cancel 1                      # UC2 cancel a meal (release reservation)
python planner.py cook 2                        # UC2 cook a meal (reduce stock)
python planner.py add pasta 300                 # add a purchase
python planner.py reset                         # start again from data/stock.csv
```

Synthetic data: `data/stock.csv`, `data/recipes.json`. The current state is kept in `state.json`.

## Tests (Robot Framework)

```bash
pip install -r requirements.txt
robot --outputdir results tests/
```

Open `results/log.html` for the detailed log. Tests are tagged with their acceptance
criterion (AC-01, AC-02, AC-03) and rule (R-01). AC-01 is data driven (test template).

## Acceptance criteria

| ID | Criterion |
|----|-----------|
| AC-01 | 500 g pasta in stock, two meals need 400 g each: 500 g reserved, 300 g on the shopping list |
| AC-02 | A planned meal is cancelled: its reservation is released and the list updates |
| AC-03 | A meal is cooked: stock is reduced and never negative |
