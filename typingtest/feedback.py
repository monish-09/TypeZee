import json
import logging

from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMessage
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import Feedback

log = logging.getLogger(__name__)
KINDS = {"idea": "Idea", "bug": "Bug", "love": "Compliment", "other": "Other"}
LIMIT, WINDOW = 3, 3600  # 3 messages per hour per person


def _who(request):
    if request.user.is_authenticated:
        return "u%s" % request.user.pk
    ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR", "")
    return "ip" + ip


@require_POST
def submit(request):
    try:
        d = json.loads(request.body)
    except (ValueError, TypeError):
        return JsonResponse({"error": "Bad request."}, status=400)
    if d.get("website"):  # hidden trap field: only bots fill it
        return JsonResponse({"ok": True})
    msg = str(d.get("message", "")).strip()
    if len(msg) < 5:
        return JsonResponse({"error": "Please write a little more (at least 5 characters)."}, status=400)
    if len(msg) > 1500:
        return JsonResponse({"error": "Message is too long (max 1500 characters)."}, status=400)
    name = str(d.get("name", "")).strip()[:60]
    email = str(d.get("email", "")).strip()[:120]
    kind = d.get("kind") if d.get("kind") in KINDS else "other"
    if email:
        try:
            validate_email(email)
        except ValidationError:
            return JsonResponse({"error": "That email address does not look right."}, status=400)
    key = "fb:" + _who(request)
    n = cache.get(key, 0)
    if n >= LIMIT:
        return JsonResponse({"error": "You have sent a few messages already. Please try again later."}, status=429)
    cache.set(key, n + 1, WINDOW)

    fb = Feedback.objects.create(user=request.user if request.user.is_authenticated else None,
                                 name=name, email=email, kind=kind, message=msg)
    who = name or (request.user.username if request.user.is_authenticated else "Guest")
    body = "New TypeZee feedback (%s)\n\nFrom: %s\nEmail: %s\nLogged in: %s\n\n%s\n" % (
        KINDS[kind], who, email or "not given", "yes" if request.user.is_authenticated else "no", msg)
    try:
        EmailMessage("TypeZee feedback: %s from %s" % (KINDS[kind], who), body,
                     to=[getattr(settings, "FEEDBACK_EMAIL", "typezeeworld@gmail.com")],
                     reply_to=[email] if email else None).send()
    except Exception:
        log.exception("feedback email failed (saved as #%s)", fb.pk)
    return JsonResponse({"ok": True})