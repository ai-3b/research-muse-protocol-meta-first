"""Temp-mail OTP: mail.tm inbox, idempotent newest-code polling."""
import re
import secrets
import string
import time
from datetime import datetime

from .client import LabError, log, make_session


class MailTm:
    """mail.tm temp inbox: create, then poll for the newest OTP code."""

    API = "https://api.mail.tm"

    def __init__(self):
        self.s = make_session()
        self.address = None
        self.password = None
        self.token = None

    def create(self):
        domains = self.s.get(self.API + "/domains", timeout=30).json()
        members = domains.get("hydra:member") or domains.get("member") or []
        if not members:
            raise LabError("mail.tm: no domain available")
        domain = members[0]["domain"]
        name = "lab" + "".join(secrets.choice(string.ascii_lowercase + string.digits)
                               for _ in range(10))
        self.address = f"{name}@{domain}"
        self.password = secrets.token_urlsafe(16)
        r = self.s.post(self.API + "/accounts",
                        json={"address": self.address, "password": self.password},
                        timeout=30)
        if r.status_code >= 400:
            raise LabError(f"mail.tm create HTTP {r.status_code}")
        r = self.s.post(self.API + "/token",
                        json={"address": self.address, "password": self.password},
                        timeout=30)
        self.token = r.json().get("token")
        return self.address, self.password

    def wait_otp(self, since_ts, timeout_s=180):
        """Idempotent: only a code from a message newer than since_ts."""
        deadline = time.time() + timeout_s
        headers = {"Authorization": f"Bearer {self.token}"}
        while time.time() < deadline:
            r = self.s.get(self.API + "/messages", headers=headers, timeout=30)
            members = (r.json().get("hydra:member") or []) if r.status_code == 200 else []
            for msg in members:
                created = msg.get("createdAt", "")
                try:
                    ts = datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()
                except Exception:
                    ts = 0
                if ts < since_ts - 5:
                    continue
                detail = self.s.get(f"{self.API}/messages/{msg['id']}",
                                    headers=headers, timeout=30).json()
                text = (detail.get("text") or "") + " " + (detail.get("subject") or "")
                m = re.search(r"\b(\d{6})\b", text)
                if m:
                    return m.group(1)
            time.sleep(3)
        raise LabError("mail.tm: OTP timeout")

