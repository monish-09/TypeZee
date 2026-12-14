import asyncio
import random
from datetime import timedelta

from channels.db import database_sync_to_async as dbs
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.contrib.auth import get_user_model
from django.db.models import Max
from django.utils import timezone

from .models import Room, RoomPlayer, Result
from .words import make_text

COUNTDOWN = 4
MAX_WPM = 300
LANGS = ("English",)  # Battle is English only
DURS = (15, 30, 60)
CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

# In-memory presence (works for one server process; use Redis when you host).
ONLINE = {}     # user id -> {"name": str, "ch": set of channel names}
WAITING = []    # quick-match queue: [{"id": user id, "lang": "English"}]
CONNECTED = {}  # room code -> set of user ids that have the room page open


def ms(dt):
    return int(dt.timestamp() * 1000)


def label(user):
    """Name shown on screen. The username stays the unique id."""
    return user.first_name or user.username


class BattleConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        self.code = self.scope["url_route"]["kwargs"]["code"].upper()
        self.group = "battle_" + self.code
        if not self.user.is_authenticated or not await self.member():
            return await self.close()
        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.accept()
        CONNECTED.setdefault(self.code, set()).add(self.user.id)
        await self.send_room()

    async def disconnect(self, code):
        await self.channel_layer.group_discard(self.group, self.channel_name)
        if hasattr(self, "user") and self.code in CONNECTED:
            CONNECTED[self.code].discard(self.user.id)
            await self.send_room()

    async def receive_json(self, c):
        a = c.get("action")
        if a == "set":
            await self.set_opts(c)
            await self.send_room()
        elif a == "leave":
            if await self.leave():
                await self.cast({"t": "closed"})
            else:
                await self.send_room()
        elif a == "start":
            d = await self.begin()
            if d:
                await self.cast(d)
                asyncio.create_task(self.timeout(d["duration"] + COUNTDOWN + 6))
        elif a == "progress":
            d = await self.progress(c)
            if d:
                await self.cast(d)
        elif a == "done":
            d = await self.done(c)
            if d:
                await self.cast(d)

    # ---- group helpers ----
    async def cast(self, data):
        await self.channel_layer.group_send(self.group, {"type": "push", "data": data})

    async def push(self, event):
        await self.send_json(event["data"])

    async def send_room(self):
        st = await self.state()
        if st:
            await self.cast(st)

    async def timeout(self, secs):
        await asyncio.sleep(secs)
        res = await self.finish_now()
        if res:
            await self.cast(res)

    # ---- database work (server is the referee) ----
    @dbs
    def member(self):
        return Room.objects.filter(code=self.code, players__user=self.user).exists()

    @dbs
    def state(self):
        room = Room.objects.filter(code=self.code).select_related("host").first()
        if not room:
            return None
        users = [p.user for p in room.players.select_related("user").order_by("joined")]
        names = [u.username for u in users]
        return {"t": "room", "labels": {u.username: label(u) for u in users}, "host": room.host.username, "language": room.language,
                "duration": room.duration, "status": room.status, "players": names,
                "quick": room.quick, "here": len(CONNECTED.get(self.code, ()))}

    @dbs
    def set_opts(self, c):
        upd = {}
        if c.get("language") in LANGS:
            upd["language"] = c["language"]
        if c.get("duration") in DURS:
            upd["duration"] = c["duration"]
        if upd:
            Room.objects.filter(code=self.code, host=self.user, status="waiting").update(**upd)

    @dbs
    def leave(self):
        room = Room.objects.filter(code=self.code, status="waiting").first()
        if not room:
            return False
        if room.host_id == self.user.id:
            room.delete()
            return True
        room.players.filter(user=self.user).delete()
        return False

    @dbs
    def begin(self):
        room = Room.objects.filter(code=self.code, host=self.user, status="waiting").first()
        if not room or room.players.count() < 2:
            return None
        room.text = make_text(room.language, room.duration)
        room.start_at = timezone.now() + timedelta(seconds=COUNTDOWN)
        room.status = "running"
        room.save()
        users = [p.user for p in room.players.select_related("user").order_by("joined")]
        names = [u.username for u in users]
        return {"t": "start", "labels": {u.username: label(u) for u in users}, "text": room.text, "start_at": ms(room.start_at),
                "server_now": ms(timezone.now()), "duration": room.duration,
                "language": room.language, "players": names}

    def _pos(self, room, pos):
        """Validate a reported position against the race clock."""
        now = timezone.now()
        if room.status != "running" or now < room.start_at:
            return None
        try:
            pos = int(pos)
        except (TypeError, ValueError):
            return None
        t = min((now - room.start_at).total_seconds(), room.duration)
        return max(0, min(pos, len(room.text), int(MAX_WPM * 5 / 60 * t) + 10))

    def _player(self):
        """Room and this player's row in ONE query (progress arrives many times a second)."""
        p = RoomPlayer.objects.select_related("room").filter(room__code=self.code, user=self.user).first()
        if not p:
            return None, None
        return p.room, p

    @dbs
    def progress(self, c):
        room, p = self._player()
        if not p:
            return None
        pos = self._pos(room, c.get("pos"))
        if pos is None or pos < p.pos:
            return None
        p.pos = pos
        p.save(update_fields=["pos"])
        t = max((timezone.now() - room.start_at).total_seconds(), 1)
        return {"t": "progress", "u": self.user.username, "pos": pos,
                "wpm": min(MAX_WPM, round(pos / 5 / (t / 60)))}

    @dbs
    def done(self, c):
        room, p = self._player()
        if not p:
            return None
        pos = self._pos(room, c.get("pos"))
        if pos is None:
            return None
        try:
            acc = max(0, min(100, int(c.get("acc", 100))))
        except (TypeError, ValueError):
            acc = 100
        p.pos, p.acc, p.done = max(p.pos, pos), acc, True
        p.save()
        late = timezone.now() > room.start_at + timedelta(seconds=room.duration + 3)
        if late or not room.players.filter(done=False).exists():
            return self._finish(room)
        return None

    @dbs
    def finish_now(self):
        room = Room.objects.filter(code=self.code).first()
        return self._finish(room) if room else None

    def _finish(self, room):
        # Only one caller can flip running -> finished, so results are saved once.
        if Room.objects.filter(pk=room.pk, status="running").update(status="finished") != 1:
            return None
        rows, labels = [], {}
        for p in room.players.select_related("user"):
            wpm = min(MAX_WPM, round(p.pos / 5 / (room.duration / 60)))
            labels[p.user.username] = label(p.user)
            rows.append({"u": p.user.username, "wpm": wpm, "acc": p.acc})
            if wpm > 0:
                Result.objects.create(user=p.user, wpm=wpm, accuracy=p.acc,
                                      duration=room.duration, language=room.language)
        rows.sort(key=lambda r: (-r["wpm"], -r["acc"]))
        return {"t": "result", "players": rows, "labels": labels}



def new_code():
    while True:
        code = "".join(random.choices(CHARS, k=5))
        if not Room.objects.filter(code=code).exists():
            return code


class LobbyConsumer(AsyncJsonWebsocketConsumer):
    """Online players, quick match queue and direct challenges."""

    async def connect(self):
        self.user = self.scope["user"]
        if not self.user.is_authenticated:
            return await self.close()
        self.uid = self.user.id
        self.ugroup = "user_%d" % self.uid
        await self.channel_layer.group_add("lobby", self.channel_name)
        await self.channel_layer.group_add(self.ugroup, self.channel_name)
        await self.accept()
        info = ONLINE.setdefault(self.uid, {"name": self.user.username, "ch": set()})
        info["ch"].add(self.channel_name)
        await self.send_online()

    async def disconnect(self, code):
        if not hasattr(self, "ugroup"):
            return
        await self.channel_layer.group_discard("lobby", self.channel_name)
        await self.channel_layer.group_discard(self.ugroup, self.channel_name)
        info = ONLINE.get(self.uid)
        if info:
            info["ch"].discard(self.channel_name)
            if not info["ch"]:
                del ONLINE[self.uid]
                WAITING[:] = [w for w in WAITING if w["id"] != self.uid]
        await self.send_online()

    async def push(self, event):
        await self.send_json(event["data"])

    async def to_user(self, uid, data):
        await self.channel_layer.group_send("user_%d" % uid, {"type": "push", "data": data})

    async def send_online(self):
        users = await self.online_info()
        await self.channel_layer.group_send("lobby", {"type": "push", "data": {"t": "online", "users": users}})

    async def receive_json(self, c):
        a = c.get("action")
        lang = c.get("language") if c.get("language") in LANGS else "English"
        if a == "find":
            WAITING[:] = [w for w in WAITING if w["id"] != self.uid]
            other = next((w for w in WAITING if w["lang"] == lang), None)
            if other:
                WAITING.remove(other)
                code = await self.make_room(other["id"], self.uid, lang)
                for uid in (other["id"], self.uid):
                    await self.to_user(uid, {"t": "go", "code": code})
            else:
                WAITING.append({"id": self.uid, "lang": lang})
                await self.send_json({"t": "searching"})
        elif a == "cancel":
            WAITING[:] = [w for w in WAITING if w["id"] != self.uid]
            await self.send_json({"t": "idle"})
        elif a == "challenge":
            tid = next((i for i, v in ONLINE.items() if v["name"] == c.get("to")), None)
            if tid is None or tid == self.uid:
                return await self.send_json({"t": "error", "msg": "That player is no longer online."})
            code = await self.make_room(self.uid, None, lang)
            await self.to_user(tid, {"t": "invite", "from": label(self.user), "code": code, "language": lang})
            await self.send_json({"t": "go", "code": code})

    @dbs
    def online_info(self):
        names = [v["name"] for v in ONLINE.values()]
        best = dict(Result.objects.filter(user__username__in=names)
                    .values_list("user__username").annotate(b=Max("wpm")))
        labels = {u.username: label(u) for u in get_user_model().objects.filter(username__in=names)}
        return [{"u": n, "name": labels.get(n, n), "best": best.get(n, 0)} for n in names]

    @dbs
    def make_room(self, host_id, guest_id, lang):
        room = Room.objects.create(code=new_code(), host_id=host_id, language=lang, duration=30, quick=True)
        RoomPlayer.objects.create(room=room, user_id=host_id)
        if guest_id:
            RoomPlayer.objects.create(room=room, user_id=guest_id)
        return room.code