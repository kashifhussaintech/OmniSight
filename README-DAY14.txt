OmniSight Day 14 — Integration package

Copy the src/, tests/, and frontend/ folders from this archive INTO your existing
OmniSight-Starter root. Merge folders; overwrite only matching files.

Changed files:
  src/api.py                          REPLACE
  src/run_history.py                  NEW
  tests/test_run_history.py           NEW
  frontend/omnisight-dashboard/src/App.jsx  REPLACE

src/browser_service.py is UNCHANGED. Its real return values are recorded by api.py.
The original demo engine cannot reliably confirm repair; null = unknown.

Add to root .gitignore:
  artifacts/*.sqlite3
  artifacts/*.sqlite3-*

Run in repo root:
  python -m pytest -q
  python -m uvicorn src.api:app --reload

In another terminal:
  cd frontend/omnisight-dashboard
  npm run dev

Open dashboard, click Run Test, then Run History. Check /api/history/metrics.
The frontend assumes the existing Vite proxy maps /api to the FastAPI server.

Commit after testing:
  git add src/api.py src/run_history.py tests/test_run_history.py frontend/omnisight-dashboard/src/App.jsx .gitignore
  git commit -m "Day 14: Persist Playwright run history and show live dashboard metrics"
  git push origin main
