# Day 09 — Integrated Upgrade

This upgrade preserves the existing Git repository and adds DOM-derived candidate recovery.

## Apply
Extract `OmniSight-Day09-Upgrade.zip` into the existing OmniSight-Starter folder, overwriting matching files. Do not delete `.git` or `.venv`.

## Test (PowerShell in project folder)

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

If the new browser tests cannot find Chromium, set the browser executable path and retry:

```powershell
$env:OMNISIGHT_CHROME_PATH = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
.\.venv\Scripts\python.exe -m pytest -q
```

Existing tests use a hardcoded Windows Chrome path. If they fail, verify that Chrome is installed at that path.

## Commit only after tests pass

```powershell
git status --short
git add src/dom_discovery.py src/self_healing.py tests/test_dom_discovery.py docs/daily-progress.md docs/day09-instructions.md
git commit -m "Day 09: Discover live DOM candidates and verify semantic recovery"
git push origin main
git log -1 --oneline
```

Check Infotact dashboard separately: a pushed commit does not prove a new qualifying calendar day. Only genuine changes on distinct dates should count.
