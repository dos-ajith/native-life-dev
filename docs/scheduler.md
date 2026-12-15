# Scheduler — running the scheduled jobs

One command runs every scheduled job: `python -m scripts.run_scheduler`.
Start it once a minute. Each run checks the clock and runs only the jobs that
are due. It is the same idea as Laravel's `php artisan schedule:run` called by
one cron line.

## What runs when

Times are in the app timezone (the `app_timezone` setting, else
`DEFAULT_TIMEZONE`).

| Job | When | Script that does the work |
|---|---|---|
| Offer timeouts: schedule route runs, move on unanswered requests, take silent Delivery Partners offline | every minute | `scripts/process_offer_timeouts.py` |
| Unpaid online orders: check links past their deadline with the payment provider, cancel unpaid orders and give the stock back | every minute | `scripts/close_unpaid_orders.py` |
| Expire deals past their acceptance deadline | every hour, at minute 00 | `scripts/expire_deals.py` |
| Expire delivery requests nobody answered in time and tell the buyer | every hour, at minute 00 | `scripts/expire_delivery_requests.py` |
| COD dues statements, and Delivery Partner statements (earnings minus dues) | 09:00, on Monday when `payout_frequency` is `weekly`, on the 1st when `monthly` | `scripts/send_dues_statements.py` |
| Remind owners of businesses without a location | daily at 10:00 | `scripts/remind_business_locations.py` |

The rules are in `app/services/scheduled_jobs.py`, and the runner is
`scripts/run_scheduler.py`.

A job only runs if the scheduler is started during its minute. If nothing runs
at 09:00 on Monday, that week's statements are skipped. They are not sent
later.

## Output

Each run prints the jobs it ran:

```
[offer_timeouts]
Scheduled 0 route run(s)
Moved on 0 unanswered request(s)
Took 0 silent Delivery Partner(s) offline
[unpaid_orders]
Settled 0 online order(s) past their payment deadline
[expire_deals]
Expired 0 deal(s) awaiting acceptance past their deadline
[expire_delivery_requests]
Expired 0 unanswered delivery request(s)
```

If a job fails, its error is logged, the other jobs still run, and the run
exits with status `1`. Otherwise the exit status is `0`.

## Running it locally (Windows, PowerShell)

Open a terminal in the project folder and activate the virtualenv:

```powershell
cd D:\native-life-api
.\.venv\Scripts\Activate.ps1
```

### One run

```powershell
python -m scripts.run_scheduler
```

This runs whatever is due right now. Most minutes, that's only the offer
timeouts and unpaid orders.

### Keep it running, like cron

```powershell
while ($true) {
    python -m scripts.run_scheduler
    Start-Sleep -Seconds (60 - (Get-Date).Second)
}
```

Press **Ctrl+C** to stop. The loop sleeps until the start of the next minute
instead of a fixed 60 seconds. A run takes about 20 seconds against a remote
database, so a fixed 60-second sleep would drift past minute 00 and skip the
hourly and daily jobs.

### Run one job now, whatever the time

Each job's script still works on its own:

```powershell
python -m scripts.process_offer_timeouts
python -m scripts.close_unpaid_orders
python -m scripts.expire_deals
python -m scripts.expire_delivery_requests
python -m scripts.send_dues_statements
python -m scripts.remind_business_locations
```

`send_dues_statements` notifies every payee who owes dues and every Delivery
Partner with a balance each time it runs,
so don't run it by hand casually against a real database.

### Point it at another database

Settings come from `.env`, but an environment variable with the same name
wins. To run the jobs against another database without editing `.env`, set
the variables in the terminal first. They last until the terminal is closed.

```powershell
$env:DATABASE_URL = "postgresql://user:password@host/dbname?sslmode=require"
$env:FCM_SERVICE_ACCOUNT_FILE = "D:\native-life-api\secrets\firebase-service-account.json"
python -m scripts.run_scheduler
```

Two things to check before you do this:

- **Same migration.** The database must be at the same Alembic revision as
  your code. Compare `alembic heads` with
  `SELECT version_num FROM alembic_version;` on that database.
- **Real push notifications.** If `PUSH_PROVIDER=fcm`, the jobs send real
  notifications. `FCM_PROJECT_ID` must be that app's Firebase project, and
  `FCM_SERVICE_ACCOUNT_FILE` must be a path that exists on your machine. The
  server's `/etc/secrets/...` path doesn't exist locally.

## Running it on a server (Linux, cron)

### 1. Try one run by hand

On the server, from the app folder, using the server's `.env`:

```bash
cd /path/to/native-life-api
.venv/bin/python -m scripts.run_scheduler
echo $?
```

It should print `[offer_timeouts]` with three lines and `[unpaid_orders]` with one, and `echo $?` should
print `0`.

### 2. Add the cron line

Open the crontab of the user that runs the app:

```bash
crontab -e
```

Add this one line, with your real path:

```
* * * * * cd /path/to/native-life-api && flock -n /tmp/nativelife-scheduler.lock .venv/bin/python -m scripts.run_scheduler >> /var/log/nativelife-scheduler.log 2>&1
```

What each part does:

| Part | Meaning |
|---|---|
| `* * * * *` | every minute |
| `cd /path/to/native-life-api` | run from the app folder, so `.env` and `scripts` are found |
| `flock -n /tmp/nativelife-scheduler.lock` | if the previous run is still going, skip this one instead of running two at once |
| `.venv/bin/python -m scripts.run_scheduler` | the scheduler, with the app's virtualenv |
| `>> /var/log/nativelife-scheduler.log 2>&1` | append the output and errors to a log file |

The user running cron must be able to write to the log file. If it can't,
use a path in its home folder, such as `~/nativelife-scheduler.log`.

Add the line once per server, and only on servers that should run jobs.
Two servers sharing one database would both run every job.

### 3. Check it's working

```bash
crontab -l
tail -f /var/log/nativelife-scheduler.log
```

New `[offer_timeouts]` and `[unpaid_orders]` blocks should appear every minute,
and `[expire_deals]` and `[expire_delivery_requests]` blocks at minute 00.

### 4. Stop it

Run `crontab -e` and delete the line, or put `#` in front of it.

### Hosts without crontab

Some platforms, such as Render, have no shell crontab. Use the platform's own
cron job feature with the schedule `* * * * *` and the command
`python -m scripts.run_scheduler`. If the plan doesn't allow cron jobs, use
the local "Point it at another database" steps above to run it from your
machine while testing.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `FileNotFoundError: ... fcm-service-account.json` | `FCM_SERVICE_ACCOUNT_FILE` points to a file that isn't on this machine | Set it to the real local path |
| `FCM rejected a push ... 403 PERMISSION_DENIED` | The service account belongs to another Firebase project | Use the key for that app's project |
| Hourly or daily jobs never run | Runs don't land in minute 00 | Start each run at the start of a minute (cron does this; locally use the loop above) |
| Nothing in the log | The cron line didn't start, or the log path isn't writable | Check `crontab -l`, run the command by hand, then check the log path |
| No live socket updates after a job | Jobs run in their own process, apart from the API's WebSocket connections | Expected; clients see the change on their next fetch or push |

## Adding a new scheduled job

1. Write the job as a script in `scripts/` with a function that does one run
   and returns a count, like `scripts/expire_deals.py`.
2. Add a `ScheduledJob` value and its timing rule to `due_jobs` in
   `app/services/scheduled_jobs.py`, with a unit test in
   `tests/unit/test_scheduled_jobs.py`.
3. Map it to its runner in `JOB_RUNNERS` in `scripts/run_scheduler.py`.
4. Add a row to the table at the top of this file.

The cron line doesn't change.
