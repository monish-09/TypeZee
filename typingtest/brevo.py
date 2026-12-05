import json
import os
import urllib.error
import urllib.request

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class BrevoBackend(BaseEmailBackend):
    def send_messages(self, messages):
        sent = 0
        for m in messages:
            data = {
                "sender": {"name": "TypeZee", "email": os.environ.get("EMAIL_USER", "")},
                "to": [{"email": e} for e in m.to],
                "subject": m.subject,
                "textContent": m.body,
            }
            for content, mimetype in getattr(m, "alternatives", []):
                if mimetype == "text/html":
                    data["htmlContent"] = content
            request = urllib.request.Request(
                "https://api.brevo.com/v3/smtp/email",
                data=json.dumps(data).encode(),
                headers={"api-key": settings.BREVO_API_KEY, "content-type": "application/json"},
            )
            try:
                urllib.request.urlopen(request, timeout=10)
                sent += 1
            except Exception as error:
                detail = error.read().decode() if isinstance(error, urllib.error.HTTPError) else error
                print("Brevo error:", detail, flush=True)
                if not self.fail_silently:
                    raise
        return sent