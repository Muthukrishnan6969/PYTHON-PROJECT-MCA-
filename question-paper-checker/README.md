# Question Paper Blueprint Checker

A 4-phase Python mini project for **Programming with Python**. Faculty register questions (with marks, topic, and difficulty), assemble a proposed paper, and check whether the paper meets the defined blueprint (**PASS** or **FAIL** with detailed mismatches).

## Folder Structure

```text
question-paper-checker/
  phase1_procedural/main.py
  phase2_oop/models.py, checker.py, main.py
  phase3_error_handling/exceptions.py, models.py, checker.py, main.py, tests/test_checker.py
  phase4_flask/app.py, models.py, checker.py, exceptions.py, templates/, static/style.css, tests/test_app.py
  README.md
```

## Sample Data (Preloaded in All Phases)
- **8 Questions** (`Q1`–`Q8`) on `Python` and `SQL` across `Easy`, `Medium`, and `Hard`
- **Blueprint:** Total `50`, Python `30`, SQL `20`, Easy `20`, Medium `20`, Hard `10`
- **PASS Paper:** `Q1, Q2, Q3, Q4, Q5`
- **FAIL Paper:** Remove `Q5` and add `Q7` (triggers `Topic SQL: expected 20, found 15`)

## How to Run Each Phase

### Phase 1 — Procedural
```bash
python3 phase1_procedural/main.py
```

### Phase 2 — Object-Oriented
```bash
python3 phase2_oop/main.py
```

### Phase 3 — Error Handling & Testing
```bash
python3 phase3_error_handling/main.py
pytest -v phase3_error_handling/tests/test_checker.py
```

### Phase 4 — Flask Front End
```bash
pip install flask
python3 phase4_flask/app.py
```
Open **http://127.0.0.1:5000** in your browser *(on macOS, if port 5000 is used by AirPlay Receiver, run `PORT=5055 python3 phase4_flask/app.py` and open `http://127.0.0.1:5055`)*.

To run Phase 4 automated tests:
```bash
pytest -v phase4_flask/tests/test_app.py
```
