import json
import random
import string
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from .models import Result, Lesson, KeyStat, Room, RoomPlayer, MAX_PLAYERS, Ghost
from django.utils import timezone
from .streak import streak_data

LANGS = ("English", "Hindi", "Urdu")


def home(request):
    return render(request, "typingtest/home.html",
                  {"lesson": None, "lesson_text": None, "lesson_lang": None})


@login_required
def lessons(request):
    items = Lesson.objects.order_by("language", "title")
    return render(request, "typingtest/lessons.html", {"lessons": items})


@login_required
def lesson_detail(request, pk):
    lesson = get_object_or_404(Lesson, pk=pk)
    clean_text = " ".join(lesson.text.split())
    return render(request, "typingtest/home.html",
                  {"lesson": lesson, "lesson_text": clean_text,
                   "lesson_lang": lesson.language})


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
    except (ValueError, KeyError, TypeError, OverflowError):
        return JsonResponse({"error": "bad data"}, status=400)
    # 120 added for the new 120s test on the home page
    if not (0 <= wpm <= 300 and 0 <= acc <= 100 and dur in (15, 30, 60, 120)):
        return JsonResponse({"error": "invalid score"}, status=400)
    if lang not in LANGS:
        return JsonResponse({"error": "bad language"}, status=400)

    def number(name, limit):
        v = d.get(name)
        return v if isinstance(v, int) and 0 <= v <= limit else None

    first_today = not Result.objects.filter(
        user=request.user, created__date=timezone.localdate()).exists()
    Result.objects.create(user=request.user, wpm=wpm, accuracy=acc,
                          duration=dur, language=lang,
                          raw=number("raw", 1000),
                          consistency=number("consistency", 100),
                          chars=str(d.get("chars", ""))[:30])
    if lang == "English":
        record_keys(request.user, d.get("keys"))
    out = {"ok": True}
    if first_today:
        out["streak_up"] = True
        out["streak"] = streak_data(request.user)["current"]
    return JsonResponse(out)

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

@login_required
def exam(request):
    return render(request, "typingtest/exam.html")


# ---------------- ghost race (best run saved per user) ----------------

import re

GHOST_KEY = re.compile(r"^tz-gh\|(English|Hindi|Urdu)\|\d{1,3}\|[01]{2}$")
GHOST_MAX = 60  # most saved ghosts per user


def ghost(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login required"}, status=401)
    rows = Ghost.objects.filter(user=request.user)
    return JsonResponse({"ghosts": {r.key: {"w": r.wpm, "g": r.data} for r in rows}})


def ghost_save(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST only"}, status=405)
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login required"}, status=401)
    try:
        d = json.loads(request.body)
        key = d["key"]
        w = int(d["w"])
        g = d["g"]
    except (ValueError, KeyError, TypeError, OverflowError):
        return JsonResponse({"error": "bad data"}, status=400)
    if not isinstance(key, str) or not GHOST_KEY.match(key):
        return JsonResponse({"error": "bad key"}, status=400)
    if not (1 <= w <= 300):
        return JsonResponse({"error": "invalid score"}, status=400)
    if (not isinstance(g, list) or not (4 <= len(g) <= 902)
            or not all(isinstance(x, (int, float)) and 0 <= x <= 20000 for x in g)):
        return JsonResponse({"error": "bad run"}, status=400)
    g = [int(x) for x in g]
    obj = Ghost.objects.filter(user=request.user, key=key).first()
    if obj is None:
        if Ghost.objects.filter(user=request.user).count() >= GHOST_MAX:
            return JsonResponse({"error": "too many"}, status=400)
        Ghost.objects.create(user=request.user, key=key, wpm=w, data=g)
        return JsonResponse({"ok": True, "saved": True})
    if w > obj.wpm:  # only a better run replaces the old one
        obj.wpm = w
        obj.data = g
        obj.save()
        return JsonResponse({"ok": True, "saved": True})
    return JsonResponse({"ok": True, "saved": False})