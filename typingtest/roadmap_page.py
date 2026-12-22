from django.db.models import Max
from django.shortcuts import render

from .models import Result
from .streak import streak_data

MIN_ACC = 92   # accuracy needed for a result to count towards a level
MIN_SEC = 30   # shortest test that counts

LEVELS = [
    (0, "Warming up", "Finding your fingers on the keys."),
    (15, "Learner", "The home row starts to feel familiar."),
    (30, "Steady", "You look at the keyboard less and less."),
    (45, "Skilled", "Most words come out without thinking."),
    (60, "Fast", "Quick, and still accurate."),
    (80, "Pro", "Typing is second nature."),
    (100, "Elite", "The top of the ladder."),
]


def roadmap(request):
    best = n_tests = n_clean = streak = 0
    user = request.user
    if user.is_authenticated:
        eng = Result.objects.filter(user=user, language="English")
        n_tests = eng.count()
        n_clean = eng.filter(accuracy__gte=MIN_ACC).count()
        best = eng.filter(accuracy__gte=MIN_ACC, duration__gte=MIN_SEC).aggregate(m=Max("wpm"))["m"] or 0
        try:
            streak = int(streak_data(user).get("current", 0))
        except Exception:
            streak = 0

    idx = 0
    for i, (thr, _, _) in enumerate(LEVELS):
        if best >= thr:
            idx = i
    top = idx == len(LEVELS) - 1

    stations = []
    for i, (thr, name, text) in enumerate(LEVELS):
        state = "done" if i < idx else "here" if i == idx else "next" if i == idx + 1 else "locked"
        stations.append({"thr": thr, "name": name, "text": text, "state": state,
                         "req": "Start here" if thr == 0 else "%d WPM at %d%% accuracy" % (thr, MIN_ACC)})

    goal = None
    missions = []
    pct = 100
    if not top:
        nthr, nname, _ = LEVELS[idx + 1]
        cur = LEVELS[idx][0]
        pct = max(0, min(100, round((best - cur) / (nthr - cur) * 100))) if user.is_authenticated else 0
        goal = {"name": nname, "thr": nthr, "need": max(nthr - best, 0)}
        missions = [
            {"text": "Reach %d WPM at %d%% accuracy in a %d second test or longer" % (nthr, MIN_ACC, MIN_SEC),
             "have": min(best, nthr), "of": nthr, "unit": "WPM"},
            {"text": "Finish 5 tests with %d%% accuracy or better" % MIN_ACC,
             "have": min(n_clean, 5), "of": 5, "unit": "tests"},
            {"text": "Practice 3 days in a row",
             "have": min(streak, 3), "of": 3, "unit": "days"},
        ]
        for m in missions:
            m["pct"] = round(m["have"] / m["of"] * 100)
            m["done"] = m["have"] >= m["of"]

    return render(request, "typingtest/roadmap.html", {
        "stations": stations, "level": LEVELS[idx][1], "best": best, "goal": goal,
        "pct": pct, "top": top, "missions": missions, "tests": n_tests,
        "guest": not user.is_authenticated, "min_acc": MIN_ACC, "min_sec": MIN_SEC,
    })