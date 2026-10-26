"""Analytics for recorded OmniSight test executions."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from src.run_history import connect, initialize


def execution_analytics(days=30):
    """Summarize execution trends over a rolling UTC date range."""
    days = int(days)

    if not 1 <= days <= 365:
        raise ValueError("days must be between 1 and 365")

    initialize()

    today = datetime.now(timezone.utc).date()
    start_date = today - timedelta(days=days - 1)

    with connect() as conn:
        rows = conn.execute(
            """
            SELECT status, duration_seconds, repaired, created_at
            FROM runs
            WHERE created_at >= ?
            ORDER BY created_at ASC
            """,
            (start_date.isoformat(),),
        ).fetchall()

    daily = {}

    for offset in range(days):
        day = (start_date + timedelta(days=offset)).isoformat()

        daily[day] = {
            "date": day,
            "total": 0,
            "passed": 0,
            "failed": 0,
            "errors": 0,
            "pass_rate": 0.0,
            "average_duration": 0.0,
            "confirmed_repairs": 0,
        }

    durations = defaultdict(list)
    all_durations = []

    for row in rows:
        try:
            timestamp = datetime.fromisoformat(row["created_at"])

            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)

            day = timestamp.astimezone(timezone.utc).date().isoformat()

        except (ValueError, TypeError):
            continue

        if day not in daily:
            continue

        item = daily[day]
        item["total"] += 1

        if row["status"] == "passed":
            item["passed"] += 1
        elif row["status"] == "failed":
            item["failed"] += 1
        elif row["status"] == "error":
            item["errors"] += 1

        duration = float(row["duration_seconds"])
        durations[day].append(duration)
        all_durations.append(duration)

        if row["repaired"] == 1:
            item["confirmed_repairs"] += 1

    for day, item in daily.items():
        if item["total"]:
            item["pass_rate"] = round(
                100 * item["passed"] / item["total"], 1
            )

        if durations[day]:
            item["average_duration"] = round(
                sum(durations[day]) / len(durations[day]), 3
            )

    trend = list(daily.values())

    total = sum(item["total"] for item in trend)
    passed = sum(item["passed"] for item in trend)
    failed = sum(item["failed"] for item in trend)
    errors = sum(item["errors"] for item in trend)
    repairs = sum(item["confirmed_repairs"] for item in trend)

    return {
        "period_days": days,
        "start_date": start_date.isoformat(),
        "end_date": today.isoformat(),
        "summary": {
            "total": total,
            "passed": passed,
            "failed": failed,
            "errors": errors,
            "pass_rate": round(100 * passed / total, 1) if total else 0.0,
            "average_duration": (
                round(sum(all_durations) / len(all_durations), 3)
                if all_durations else 0.0
            ),
            "confirmed_repairs": repairs,
        },
        "daily_trend": trend,
    }
