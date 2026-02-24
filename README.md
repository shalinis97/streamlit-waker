# Streamlit App Waker

Automatically wakes Streamlit Community Cloud apps every day so they are
ready before users arrive.  Apps on Community Cloud go to sleep after ~7 days
of inactivity; visiting the URL triggers a spin-up that can take 30–60 s.
This script does that automatically.

## Files

| File | Purpose |
|------|---------|
| `wake_apps.py` | Core wake-up logic (run this directly for a one-shot run) |
| `schedule_runner.py` | Option 1 — keeps running and triggers at 06:00 daily |
| `.github/workflows/wake_apps.yml` | Option 3b — GitHub Actions (cloud, no machine needed) |

---

## Quick start (one-shot run)

```bash
pip install requests
python wake_apps.py
```

Output is printed to the console **and** appended to `wake_apps.log`.

---

## Scheduling Options

### Option 1 — Python `schedule` library (any OS)

Best for: quick setup when you have a machine that stays on (desktop, server, Raspberry Pi).

**Install:**
```bash
pip install schedule requests
```

**Run in the foreground (you will see live output):**
```bash
python schedule_runner.py
```

**Run silently in the background on macOS / Linux:**
```bash
nohup python /full/path/to/schedule_runner.py &>> schedule_runner.log &
echo "PID: $!"   # Save this PID to stop the process later
```

**Stop the background process:**
```bash
pkill -f schedule_runner.py
# or: kill <PID>
```

**Limitations:**
- Stops if your machine reboots (use a cron `@reboot` rule or a systemd service to auto-restart).
- Time is in *local system time*.

---

### Option 2 — cron job (macOS / Linux)

Best for: reliable scheduling on a machine you own without needing a Python
process to stay alive.

#### Step-by-step setup

1. Find the full path to your Python interpreter:
   ```bash
   which python3
   # Example output: /usr/local/bin/python3
   ```

2. Find the full path to `wake_apps.py`:
   ```bash
   realpath wake_apps.py
   # Example: /Users/you/scheduler_projects/wake_apps.py
   ```

3. Open the crontab editor:
   ```bash
   crontab -e
   ```

4. Add this line (replace paths with your actual paths):
   ```
   0 6 * * * /usr/local/bin/python3 /Users/you/scheduler_projects/wake_apps.py >> /Users/you/scheduler_projects/wake_apps.log 2>&1
   ```

   **Cron field reference:**
   ```
   ┌─ minute  (0–59)
   │ ┌─ hour  (0–23, local time)
   │ │ ┌─ day of month  (1–31)
   │ │ │ ┌─ month  (1–12)
   │ │ │ │ ┌─ day of week  (0=Sun … 6=Sat)
   │ │ │ │ │
   0 6 * * *   /usr/local/bin/python3 /path/to/wake_apps.py
   ```

5. Save and exit (`Esc` → `:wq` in vim, or `Ctrl+X` → `Y` in nano).

6. Verify the cron job was saved:
   ```bash
   crontab -l
   ```

#### macOS note
On macOS you may need to grant *Full Disk Access* to `cron` in
**System Settings → Privacy & Security → Full Disk Access**.

---

### Option 3a — Windows Task Scheduler

Best for: Windows machines that stay on (desktop, laptop with sleep disabled).

#### Step-by-step setup

1. Open **Task Scheduler** (search for it in the Start menu).

2. In the right-hand panel click **Create Basic Task…**

3. **Name:** `WakeStreamlitApps`
   **Description:** Wakes Streamlit Community Cloud apps daily.

4. **Trigger:** Daily
   **Start time:** 6:00:00 AM
   **Recur every:** 1 day

5. **Action:** Start a program
   - **Program/script:**
     ```
     C:\Python312\python.exe
     ```
     *(adjust to your Python installation path — run `where python` in cmd to find it)*
   - **Add arguments:**
     ```
     C:\Users\YourName\scheduler_projects\wake_apps.py
     ```
   - **Start in:**
     ```
     C:\Users\YourName\scheduler_projects
     ```

6. Click **Finish**.

7. Right-click the new task → **Properties** → **Conditions** tab:
   Uncheck *"Start the task only if the computer is on AC power"* if you want it
   to run on battery too.

8. To test immediately: right-click the task → **Run**.
   Check `wake_apps.log` in the project folder for output.

---

### Option 3b — GitHub Actions (cloud, recommended for reliability)

Best for: fully automated cloud scheduling — **your machine does not need to be on**.

GitHub provides free runner minutes for public repositories (and a generous
free quota for private ones).

#### Setup

1. Push this project to a GitHub repository:
   ```bash
   git init
   git add .
   git commit -m "Add Streamlit waker"
   gh repo create streamlit-waker --public --push --source=.
   ```

2. The workflow file is already at `.github/workflows/wake_apps.yml`.
   GitHub will detect it automatically.

3. Go to your repo on GitHub → **Actions** tab.
   You should see the `Wake Streamlit Apps` workflow listed.

4. To trigger it manually right now: click the workflow → **Run workflow**.

5. To view logs: click any completed run → `wake-apps` job → expand the
   `Wake up Streamlit apps` step.  A `wake_apps.log` artifact is also
   uploaded after each run (retained for 14 days).

#### Schedule

The default cron in the workflow is `0 6 * * *` **(06:00 UTC)**.
To change it, edit `.github/workflows/wake_apps.yml`:

```yaml
schedule:
  - cron: "0 8 * * *"   # 08:00 UTC  =  09:00 BST  =  03:00 EST
```

Use [crontab.guru](https://crontab.guru) to build the expression you need.

---

## Configuration

All tuneable values are at the top of `wake_apps.py`:

| Constant | Default | Meaning |
|----------|---------|---------|
| `APPS` | (the two URLs) | List of URLs to wake |
| `REQUEST_TIMEOUT` | `60` s | Per-request timeout |
| `MAX_RETRIES` | `3` | App-level retries per URL |
| `RETRY_WAIT_SECONDS` | `10` s | Wait between retries |
| `LOG_FILE` | `wake_apps.log` | Log file path |

---

## Sample log output

```
2026-02-24 06:00:01  [INFO]  ============================================================
2026-02-24 06:00:01  [INFO]  Starting wake-up run for 2 app(s).
2026-02-24 06:00:01  [INFO]  ============================================================
2026-02-24 06:00:01  [INFO]  Waking up: https://multidoc-rag-app.streamlit.app/
2026-02-24 06:00:34  [INFO]    [OK] https://multidoc-rag-app.streamlit.app/ responded with HTTP 200 (attempt 1/3). Elapsed: 32.8s
2026-02-24 06:00:34  [INFO]  Waking up: https://cinematch-mrs.streamlit.app/
2026-02-24 06:01:02  [INFO]    [OK] https://cinematch-mrs.streamlit.app/ responded with HTTP 200 (attempt 2/3). Elapsed: 28.1s
2026-02-24 06:01:02  [INFO]  ------------------------------------------------------------
2026-02-24 06:01:02  [INFO]  Run complete.  Summary:
2026-02-24 06:01:02  [INFO]    https://multidoc-rag-app.streamlit.app/  →  SUCCESS
2026-02-24 06:01:02  [INFO]    https://cinematch-mrs.streamlit.app/  →  SUCCESS
2026-02-24 06:01:02  [INFO]  ============================================================
```
