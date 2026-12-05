import csv
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count, Max, Sum, F
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .models import Result, KeyStat

RANGES = [("day", "last day", 1), ("week", "last week", 7), ("month", "last month", 30),
          ("3months", "last 3 months", 90), ("all", "all time", None)]


def day_of(dt):
    return timezone.localtime(dt).date() if timezone.is_aware(dt) else dt.date()


def streaks(days):
    today = day_of(timezone.now())
    longest = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        longest = max(longest, run)
        prev = d
    current = run if prev and (today - prev).days <= 1 else 0
    monday = today - timedelta(days=today.weekday())
    week = [{"name": n, "done": monday + timedelta(i) in days}
            for i, n in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])]
    start = monday - timedelta(weeks=11)
    cells = [{"date": start + timedelta(i), "done": start + timedelta(i) in days}
             for i in range(84)]
    return {"current": current, "longest": longest, "week": week, "cells": cells}


def clock(sec):
    return "%02d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


@login_required
def profile(request):
    everything = Result.objects.filter(user=request.user)

    key = request.GET.get("range", "all")
    days = {k: d for k, _, d in RANGES}
    if key not in days:
        key = "all"
    qs = everything
    if days[key]:
        qs = qs.filter(created__gte=timezone.now() - timedelta(days=days[key]))
    qs = qs.order_by("-created")

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="typezee-results.csv"'
        out = csv.writer(response)
        out.writerow(["date", "language", "time", "wpm", "raw", "accuracy", "consistency", "chars"])
        for r in qs:
            out.writerow([r.created.isoformat(), r.language, r.duration, r.wpm,
                          r.raw, r.accuracy, r.consistency, r.chars])
        return response

    fields = ("wpm", "raw", "accuracy", "consistency")
    top = qs.aggregate(**{"max_" + f: Max(f) for f in fields})
    avg = qs.aggregate(**{"avg_" + f: Avg(f) for f in fields})
    last = qs[:10].aggregate(**{"last_" + f: Avg(f) for f in fields})

    def show(v, unit=""):
        return "–" if v is None else f"{round(v)}{unit}"

    stats = []
    for f, name, unit in [("wpm", "wpm", ""), ("raw", "raw wpm", ""),
                          ("accuracy", "accuracy", "%"), ("consistency", "consistency", "%")]:
        stats += [("highest " + name, show(top["max_" + f], unit)),
                  ("average " + name, show(avg["avg_" + f], unit)),
                  (f"average {name} (last 10)", show(last["last_" + f], unit))]

    bests = []
    for sec in (15, 30, 60, 120):
        r = everything.filter(duration=sec).order_by("-wpm", "-accuracy").first()
        bests.append({"sec": sec, "r": r})

    total = everything.aggregate(n=Count("id"), t=Sum("duration"), best=Max("wpm"),
                                 avg=Avg("wpm"), acc=Avg("accuracy"))
    xp = total["n"] * 10          # har test = 10 XP, 100 XP = 1 level
    filtered = qs.aggregate(n=Count("id"), t=Sum("duration"), w=Sum(F("wpm") * F("duration")))

    try:
        limit = max(10, min(int(request.GET.get("n", 10)), 500))
    except ValueError:
        limit = 10

    recent = list(everything.order_by("-created")[:20])[::-1]
    chart = {"labels": [day_of(r.created).strftime("%d %b") for r in recent],
             "wpm": [r.wpm for r in recent]}

    keys = {s.key: s for s in KeyStat.objects.filter(user=request.user, attempts__gt=0)}
    keyboard = []
    for row in ("qwertyuiop", "asdfghjkl", "zxcvbnm"):
        line = []
        for k in row:
            s = keys.get(k)
            pct = round(s.errors * 100 / s.attempts) if s else 0
            line.append({"k": k, "pct": pct, "heat": min(pct * 4, 100)})
        keyboard.append(line)
    weak = sorted((x for line in keyboard for x in line if x["pct"]),
                  key=lambda x: -x["pct"])[:5]

    return render(request, "typingtest/profile.html", {
        "total": total["n"], "time_all": clock(total["t"] or 0),
        "best": total["best"] or 0, "avg": round(total["avg"] or 0),
        "acc": round(total["acc"] or 0),
        "level": xp // 100 + 1, "xp": xp % 100,
        "bests": bests, "stats": stats,
        "count": filtered["n"], "time": clock(filtered["t"] or 0),
        "words_typed": round((filtered["w"] or 0) / 60),
        "ranges": RANGES, "range": key,
        "history": qs[:limit], "more": filtered["n"] > limit and limit < 500,
        "next_n": limit + 10,
        "streak": streaks({day_of(d) for d in everything.values_list("created", flat=True)}),
        "chart": chart, "keyboard": keyboard, "weak": weak,
    })