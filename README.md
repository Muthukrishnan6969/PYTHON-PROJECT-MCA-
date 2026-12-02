# Blueprint Repair Studio

A locally runnable Flask + SQLite web application for faculty to define assessment blueprints, assemble question papers, and repair topic or difficulty mismatches using interactive **What-If Question Swaps**.

## Features

1. **Question Bank (`/questions`)**: Add, edit, and filter questions by topic and difficulty with positive whole-number marks.
2. **Blueprint Editor (`/blueprints`)**: Create and edit named blueprints with total marks, topic targets, and difficulty targets (server-validated to sum to total marks; `0` allowed for individual targets).
3. **Paper Builder (`/papers`)**: Create, save, and reopen named papers linked to a blueprint, select unique questions with a live running marks total, and save drafts before checking.
4. **Results & What-If Question Swaps (`/papers/<id>/results`)**:
   - Row-by-row comparison (`Match`, `Short by N`, `Over by N`) across Total, every Topic (treating missing blueprint topics as `0`), and every Difficulty.
   - Up to 3 ranked equal-mark single-question swap suggestions from unused questions in the bank, highlighting any requirement that gets worse.
   - Non-destructive **Preview Swap** in the browser before clicking **Apply Swap** to persist and recalculate on the server.

## Setup & Launch

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PORT=5051 python3 app.py
```

Open **http://127.0.0.1:5051** in your browser.

To run the automated test suite:

```bash
pytest
```

## Deploying for a Live URL (Free Tier)

### Option 1: PythonAnywhere (Easiest for SQLite)
1. Create a free account at [pythonanywhere.com](https://www.pythonanywhere.com).
2. Upload this project folder (or clone it from GitHub) into `/home/<username>/blueprint-repair-studio`.
3. Open a Bash console on PythonAnywhere and run:
   ```bash
   cd ~/blueprint-repair-studio
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. In the **Web** tab, create a manual Python web app, set the **Virtualenv** path to `/home/<username>/blueprint-repair-studio/.venv`, and in the **WSGI configuration file** point it to:
   ```python
   import sys
   sys.path.insert(0, '/home/<username>/blueprint-repair-studio')
   from app import app as application
   ```
5. Click **Reload** to get your live URL: `https://<username>.pythonanywhere.com`.

### Option 2: Render (via GitHub)
1. Push this project to a GitHub repository.
2. Create a **Web Service** on [render.com](https://render.com) connected to the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn -w 1 --threads 4 -b 0.0.0.0:$PORT app:app`

---

## Question Paper Blueprint Checker (4-Phase Mini Project)

Each phase is independently runnable:
- **Phase 1 (Procedural):** `python3 phase1_procedural.py`
- **Phase 2 (OOP):** `python3 phase2_oop.py`
- **Phase 3 (Error Handling & Validation):** `python3 phase3_error_handling.py`
- **Phase 4 (Flask Web App):**
  ```bash
  PORT=5052 .venv/bin/python phase4_app.py
  ```
  Open **http://127.0.0.1:5052** in your browser.

### Phase 4 Demo Steps
1. **Question Bank (`/questions`):** View preloaded `Q1`–`Q7`, test adding a valid question (or invalid topic/duplicate ID to see Phase 3 validation).
2. **Paper Builder (`/paper`):** Default `Q1`–`Q6` (50 marks) is selected. Click **View Blueprint Report** to see `Databases: Short by 5` and `Networking: Over by 5`.
3. **Blueprint Report (`/report`):** Click **Back to Paper Builder**, uncheck `Q6`, check `Q7`, click **Save Proposed Paper**, and reopen **View Blueprint Report** to confirm **Paper Matches Blueprint**.


