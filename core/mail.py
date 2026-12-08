import resend
from django.core.mail.backends.base import BaseEmailBackend


class ResendEmailBackend(BaseEmailBackend):
    def __init__(self, api_key=None, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_key = api_key

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        resend.api_key = self.api_key
        sent = 0
        for m in email_messages:
            params = {"from": m.from_email, "to": list(m.to), "subject": m.subject}
            html = next((c for c, t in getattr(m, "alternatives", []) if t == "text/html"), None)
            if html:
                params["html"] = html
            else:
                params["text"] = m.body
            try:
                resend.Emails.send(params)
                sent += 1
            except Exception:
                if not self.fail_silently:
                    raise
        return sent