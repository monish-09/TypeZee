from django.db import models
from django.contrib.auth.models import User

MAX_PLAYERS = 9  # host + up to 8 friends


class Lesson(models.Model):
    title = models.CharField(max_length=100)
    language = models.CharField(max_length=20, default="English")
    text = models.TextField()

    def __str__(self):
        return self.title


class Result(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    wpm = models.PositiveIntegerField()
    accuracy = models.PositiveIntegerField()
    duration = models.PositiveIntegerField()
    language = models.CharField(max_length=20, default="English")   # <-- nayi line
    created = models.DateTimeField(auto_now_add=True)
    raw = models.PositiveIntegerField(null=True, blank=True)
    consistency = models.PositiveIntegerField(null=True, blank=True)
    chars = models.CharField(max_length=30, blank=True, default="")


class KeyStat(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    key = models.CharField(max_length=1)
    attempts = models.PositiveIntegerField(default=0)
    errors = models.PositiveIntegerField(default=0)
    confused = models.JSONField(default=dict)

    class Meta:
        unique_together = ("user", "key")


class Room(models.Model):
    code = models.CharField(max_length=5, unique=True)
    host = models.ForeignKey(User, on_delete=models.CASCADE, related_name="hosted_rooms")
    language = models.CharField(max_length=20, default="English")
    duration = models.PositiveIntegerField(default=30)
    status = models.CharField(max_length=10, default="waiting")  # waiting / running / finished
    text = models.TextField(blank=True)
    quick = models.BooleanField(default=False)   # quick match / challenge: starts automatically
    start_at = models.DateTimeField(null=True, blank=True)
    created = models.DateTimeField(auto_now_add=True)


class RoomPlayer(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="players")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    pos = models.PositiveIntegerField(default=0)     # correct characters typed
    acc = models.PositiveIntegerField(default=100)
    done = models.BooleanField(default=False)
    joined = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("room", "user")

class Region(models.Model):
    user = models.OneToOneField("auth.User", on_delete=models.CASCADE, related_name="region")
    country = models.CharField(max_length=40)
    state = models.CharField(max_length=40)


class Feedback(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    name = models.CharField(max_length=60, blank=True)
    email = models.CharField(max_length=120, blank=True)
    kind = models.CharField(max_length=10, default="other")
    message = models.TextField()
    created = models.DateTimeField(auto_now_add=True)


class Ghost(models.Model):
    """Best run for the Ghost Race, one per user and test type (language, time, punctuation, numbers)."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="ghosts")
    key = models.CharField(max_length=40)           # e.g. "tz-gh|English|30|00"
    wpm = models.PositiveIntegerField()
    data = models.JSONField(default=list)           # typed length at each second
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "key")