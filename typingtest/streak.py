from datetime import timedelta
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.utils import timezone
from .models import Result

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def streak_data(user):
    today = timezone.localdate()
    rows = (Result.objects.filter(user=user)
            .annotate(day=TruncDate("created"))
            .values("day").annotate(n=Count("id")))
    counts = {r["day"]: r["n"] for r in rows}

    done_today = counts.get(today, 0) > 0
    d = today if done_today else today - timedelta(days=1)
    current = 0
    while counts.get(d, 0) > 0:
        current += 1
        d -= timedelta(days=1)

    best = run = 0
    prev = None
    for day in sorted(counts):
        run = run + 1 if prev and (day - prev).days == 1 else 1
        best = max(best, run)
        prev = day
    best = max(best, current)

    monday = today - timedelta(days=today.weekday())
    week = []
    for i in range(7):
        day = monday + timedelta(days=i)
        week.append({"name": DAY_NAMES[i], "on": counts.get(day, 0) > 0, "today": day == today})

    start = monday - timedelta(weeks=11)
    cal = []
    for i in range(84):
        day = start + timedelta(days=i)
        cal.append({"date": day.isoformat(), "n": counts.get(day, 0), "future": day > today})

    return {"current": current, "best": best, "done_today": done_today,
            "week": week, "cal": cal}