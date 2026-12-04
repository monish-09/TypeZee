import json
import random
import string
from django.conf import settings
from .streaks import streak_data
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Max, Avg, Count
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from .models import Result, Lesson, KeyStat, Room, RoomPlayer, MAX_PLAYERS

LANGS = ("English", "Hindi", "Urdu")


def home(request):
    return render(request, "typingtest/home.html",
                  {"lesson": None, "lesson_text": None, "lesson_lang": None})

def lessons(request):
    items = Lesson.objects.order_by("language", "title")
    return render(request, "typingtest/lessons.html", {"lessons": items})


def lesson_detail(request, pk):
    lesson = get_object_or_404(Lesson, pk=pk)
    clean_text = " ".join(lesson.text.split())
    return render(request, "typingtest/home.html",
                  {"lesson": lesson, "lesson_text": clean_text,
                   "lesson_lang": lesson.language})

def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})


def leaderboard(request):
    lang = request.GET.get("lang", "English")
    if lang not in LANGS:
        lang = "English"
    best = (Result.objects.filter(language=lang)
            .values("user__username")
            .annotate(best=Max("wpm"))
            .order_by("-best"))
    rows = [[r["user__username"], r["best"]] for r in best[:10]]
    me = None
    if request.user.is_authenticated:
        mine = (Result.objects.filter(user=request.user, language=lang)
                .aggregate(m=Max("wpm"))["m"])
        if mine is not None:
            ahead = (Result.objects.filter(language=lang).values("user")
                     .annotate(b=Max("wpm")).filter(b__gt=mine).count())
            me = {"rank": ahead + 1, "best": mine}
    return render(request, "typingtest/leaderboard.html",
                  {"rows": rows, "lang": lang, "me": me})

def themes(request):
    return render(request, "typingtest/themes.html")

def record_keys(user, keys):
    if not isinstance(keys, dict):
        return
    for k, v in list(keys.items())[:26]:
        if len(k) != 1 or k not in string.ascii_lowercase:
            continue
        try:
            att = int(v["a"])
            err = int(v["e"])
            conf = v.get("c", {})
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
        if not (0 <= err <= att <= 2000):
            continue
        obj, _ = KeyStat.objects.get_or_create(user=user, key=k)
        obj.attempts += att
        obj.errors += err
        c = obj.confused
        if isinstance(conf, dict):
            for ch, n in list(conf.items())[:10]:
                if len(ch) == 1 and isinstance(n, int) and 0 < n <= 2000:
                    c[ch] = c.get(ch, 0) + n
        obj.confused = c
        obj.save()

def save_result(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login required"}, status=401)
    try:
        d = json.loads(request.body)
        wpm = int(d["wpm"])
        acc = int(d["accuracy"])
        dur = int(d["duration"])
        lang = d.get("language", "English")
    except (ValueError, KeyError, TypeError):
        return JsonResponse({"error": "bad data"}, status=400)
    # 120 added for the new 120s test on the home page
    if not (0 <= wpm <= 300 and 0 <= acc <= 100 and dur in (15, 30, 60, 120)):
        return JsonResponse({"error": "invalid score"}, status=400)
    if lang not in LANGS:
        return JsonResponse({"error": "bad language"}, status=400)
    Result.objects.create(user=request.user, wpm=wpm, accuracy=acc,
                          duration=dur, language=lang)
    if lang == "English":
        record_keys(request.user, d.get("keys"))
    return JsonResponse({"ok": True})

@login_required
def profile(request):
    qs = Result.objects.filter(user=request.user)
    s = qs.aggregate(total=Count("id"), best=Max("wpm"),
                     avg=Avg("wpm"), acc=Avg("accuracy"))
    summary = {
        "total": s["total"],
        "best": s["best"] or 0,
        "avg": round(s["avg"] or 0),
        "acc": round(s["acc"] or 0),
    }
    recent = list(qs.order_by("-created")[:20])
    recent.reverse()
    top = max([r.wpm for r in recent], default=1) or 1
    bars = [{"wpm": r.wpm, "h": max(4, round(r.wpm / top * 100)),
             "date": r.created} for r in recent]
    history = qs.order_by("-created")[:10]
    key_stats = {}
    for s in KeyStat.objects.filter(user=request.user):
        top = max(s.confused, key=s.confused.get) if s.confused else ""
        key_stats[s.key] = [s.attempts, s.errors, top]
    return render(request, "typingtest/profile.html",
                  {"summary": summary, "bars": bars, "history": history,
                   "key_stats": key_stats, "streak": streak_data(request.user)})


# ---------------- Battle (multiplayer rooms) ----------------

@login_required
def battle(request):
    return render(request, "typingtest/battle.html")


@login_required
def battle_create(request):
    if request.method != "POST":
        return redirect("battle")
    chars = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        code = "".join(random.choices(chars, k=5))
        if not Room.objects.filter(code=code).exists():
            break
    room = Room.objects.create(code=code, host=request.user)
    RoomPlayer.objects.create(room=room, user=request.user)
    return redirect("battle_room", code=code)


@login_required
def battle_join(request):
    code = request.POST.get("code", "").strip().upper()
    if len(code) != 5:
        messages.error(request, "Enter the 5-character room ID.")
        return redirect("battle")
    return redirect("battle_room", code=code)


@login_required
def battle_room(request, code):
    room = Room.objects.filter(code=code.upper()).first()
    if not room:
        messages.error(request, "Room not found. Check the ID and try again.")
        return redirect("battle")
    if room.status != "waiting":
        messages.error(request, "This battle has already started or ended.")
        return redirect("battle")
    if not room.players.filter(user=request.user).exists():
        if room.players.count() >= MAX_PLAYERS:
            messages.error(request, "Room is full (host + 8 friends).")
            return redirect("battle")
        RoomPlayer.objects.create(room=room, user=request.user)
    return render(request, "typingtest/battle_room.html", {"code": room.code})


# ---------------- guide (typeZee) ----------------

def guide(request):
    weak = []
    if request.user.is_authenticated:
        rows = [(s.errors / s.attempts, s.key)
                for s in KeyStat.objects.filter(user=request.user, attempts__gte=10, errors__gt=0)]
        rows.sort(reverse=True)
        weak = [k for _, k in rows[:6]]
    return render(request, "typingtest/guide.html",
                  {"weak": weak, "video": getattr(settings, "GUIDE_VIDEO_URL", "")})

# ---------------- exam (typeZee) ----------------

def exam(request):
    return render(request, "typingtest/exam.html")