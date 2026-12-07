# Reproduce the demo candidate (for a teammate)

Takes about 10 minutes. Write down what you see and send it to the team.

1. Download the repository (green **Code** button, **Download ZIP**) or `git pull`.
   Check that the latest commit on `main` is the release candidate named in the release notes.
2. Install the test tool: `pip install -r requirements.txt`
3. Run all tests: `robot --outputdir results tests/`
   **Expected:** `36 tests, 36 passed, 0 failed`. Open `results/log.html`.
4. Start the app: double-click `start.bat` (Windows) or `python app.py`.
5. Core workflow (AC-01): log in as Max (PIN 1111), plan **Pasta bake** and **Pasta pesto**.
   **Expected:** warning "missing 300 g pasta", inventory 500 g reserved, shopping list 300 g.
6. Changed behaviour (F-5): log out, log in as João (2222), press **Reset demo**.
   **Expected:** message "Reset is blocked: there are meals planned by Max", both meals stay.
7. Regression: log in as Max again, cancel meal 1.
   **Expected:** works, the free pasta goes to meal 2, shopping list 0 g.

Record: your name, date, commit, results of steps 3, 5, 6, 7 (pass / fail) and anything odd.
