from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils import timezone

from .models import Result

LANGS = ("English", "Hindi", "Urdu")
TIMES = ("15", "30", "60", "120")   # save_result bhi yahi durations save karta hai


def pick(value, allowed, default):
    return value if value in allowed else default


@login_required
def leaderboard(request):
    g = request.GET
    period = pick(g.get("period"), ("all", "weekly", "daily"), "all")
    lang = pick(g.get("lang"), LANGS, "English") if period == "daily" else "English"
    typed = g.get("time", "").strip()     # search box ya Time buttons se
    seconds = int(pick(typed, TIMES, "15"))
    bad_time = typed != "" and typed not in TIMES
    sort = pick(g.get("sort"), ("score", "acc"), "score")
    xp_mode = period == "weekly"

    qs = Result.objects.filter(language=lang)
    now = timezone.localtime()
    if period == "weekly":
        qs = qs.filter(created__gte=now - timedelta(days=7))
    else:
        qs = qs.filter(duration=seconds)
        if period == "daily":
            qs = qs.filter(created__gte=now.replace(hour=0, minute=0, second=0, microsecond=0))

    users = {}
    fields = ("user_id", "user__username", "user__first_name", "wpm", "accuracy", "raw", "duration")
    for r in qs.order_by("-wpm", "-accuracy").values(*fields).iterator():
        u = users.get(r["user_id"])
        if u is None:   # pehla result = is user ka best
            u = users[r["user_id"]] = {
                "id": r["user_id"], "name": r["user__first_name"] or r["user__username"],
                "wpm": r["wpm"], "acc": r["accuracy"], "raw": r["raw"], "xp": 0, "sec": 0, "acc_sum": 0, "n": 0}
        u["xp"] += 10           # har test = 10 XP
        u["sec"] += r["duration"]
        u["acc_sum"] += r["accuracy"]
        u["n"] += 1

    rows = list(users.values())
    for u in rows:
        if xp_mode:
            u["acc"] = round(u["acc_sum"] / u["n"])
            u["value"] = u["xp"]
            u["extra"] = f'{u["sec"] // 60}m {u["sec"] % 60}s'
        else:
            u["value"] = u["wpm"]
            u["extra"] = "–" if u["raw"] is None else u["raw"]

    by_score = sorted(rows, key=lambda u: (-u["value"], -u["acc"]))
    ranked = sorted(rows, key=lambda u: (-u["acc"], -u["value"])) if sort == "acc" else by_score
    for i, u in enumerate(ranked, 1):
        u["rank"] = i

    me = my_page = None
    if request.user.is_authenticated:
        for i, u in enumerate(by_score, 1):
            if u["id"] == request.user.id:
                me = {"rank": i, "value": u["value"]}
                my_page = (u["rank"] - 1) // 50 + 1

    page = Paginator(ranked, 50).get_page(g.get("page"))

    def url(**changes):
        q = g.copy()
        q.pop("page", None)
        if bad_time:
            q.pop("time", None)
        for k, v in changes.items():
            q[k] = v
        return "?" + q.urlencode()

    def chips(key, current, options):
        return [{"key": key, "label": label, "icon": icon, "on": value == current, "url": url(**{key: value})}
                for value, label, icon in options]

    groups = [chips("period", period, [("all", "All-time", "fa-globe"), ("weekly", "Weekly XP", "fa-calendar"),
                                       ("daily", "Daily", "fa-sun")])]
    if not xp_mode:
        groups.append(chips("time", str(seconds), [("15", "Time 15", "fa-clock"), ("60", "Time 60", "fa-clock")]))
    groups.append(chips("sort", sort, [("score", "Top XP" if xp_mode else "Fastest", "fa-bolt"),
                                       ("acc", "Most perfect", "fa-bullseye")]))
    if period == "daily":   # language sirf Daily mein
        groups.append(chips("lang", lang, [(x, x, "fa-language") for x in LANGS]))

    title = {"Hindi": "विश्व रैंकिंग", "Urdu": "عالمی درجہ بندی"}.get(lang, "World Ranking")

    top = by_score[:3] if sort == "score" else ranked[:3]

    # search form submit hone par baaki filters (period, sort, lang) bane rahein
    keep = [(k, v) for k, v in g.items() if k not in ("time", "page")]

    return render(request, "typingtest/leaderboard.html", {
        "seconds": seconds, "times": TIMES, "keep": keep, "xp_mode": xp_mode,
        "bad_time": typed[:10] if bad_time else "",
        "page": page,
        "me": me, "my_page": my_page, "groups": groups, "title": title,
        "unit": "XP" if xp_mode else "WPM", "col3": "Time typed" if xp_mode else "Raw WPM",
        "base": url(),
        "slots": [(n, top[n - 1] if len(top) >= n else None) for n in (1, 2, 3)],
    })