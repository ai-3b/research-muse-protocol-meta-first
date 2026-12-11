"""Protocol client: documented muse.ai native-auth flow, clean-room."""
import re
import random
import uuid
from datetime import datetime, timezone

BASE = "https://muse.ai"
AUTH = "https://auth.meta.com"


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


class LabError(Exception):
    """Business rejection / geo gate: batch must stop, not retry blindly."""


# ---------------------------------------------------------------- session
def make_session(proxy=None, impersonate="chrome142"):
    try:
        from curl_cffi import requests as creq
        s = creq.Session(impersonate=impersonate)
    except ImportError:
        import requests
        s = requests.Session()
        log("WARN curl_cffi missing, falling back to requests (fingerprint differs)")
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    return s


def cookie_header(session):
    try:
        items = session.cookies.get_dict()
    except Exception:
        items = {}
    return "; ".join(f"{k}={v}" for k, v in items.items())


# ---------------------------------------------------------------- protocol
class ProtocolClient:
    """Documented muse.ai native-auth flow, reimplemented clean-room."""

    def __init__(self, proxy=None, lang="ja", impersonate="chrome142", session=None):
        self.s = session or make_session(proxy, impersonate)
        self.lang = lang
        self.csrf = None
        self.vm_id = None
        self.disclosure = {}

    def _headers(self, extra=None):
        h = {"Accept-Language": self.lang}
        if self.csrf:
            h["X-Hatch-CSRF-Token"] = self.csrf
        if extra:
            h.update(extra)
        return h

    def _post(self, url, payload, stage):
        r = self.s.post(url, json=payload, headers=self._headers(), timeout=30)
        if r.status_code >= 400:
            raise LabError(f"{stage} HTTP {r.status_code}: {r.text[:200]}")
        try:
            return r.json()
        except Exception:
            return {}

    def open_home(self):
        r = self.s.get(BASE + "/", headers=self._headers(), timeout=30)
        if r.status_code >= 400:
            raise LabError(f"open_home HTTP {r.status_code}")
        return r.text

    def restart(self):
        data = self._post(BASE + "/api/auth/native/restart", {"resume": False}, "restart")
        self.csrf = data.get("csrf_token") or self.csrf
        return data

    def send_otp(self, email):
        return self._post(BASE + "/api/auth/native/send-otp", {"email": email}, "send-otp")

    def confirm_otp(self, code):
        return self._post(BASE + "/api/auth/native/confirm-otp", {
            "otp_code": code,
            "remember_device": True,
            "supports_muse_link_transparency": True,
        }, "confirm-otp")

    def register_completion(self, dob, first_name, last_name, tos_version=""):
        payload = {
            "date_of_birth": dob,
            "first_name": first_name,
            "last_name": last_name,
            "remember_device": True,
        }
        if tos_version:
            payload["tos_content_version"] = tos_version
        return self._post(BASE + "/api/auth/native/register-completion",
                          payload, "register-completion")

    def activate_session(self, frl_access_token):
        """Session bootstrap; parses geo gate + dynamic disclosure."""
        r = self.s.post(AUTH + "/hatch/session/bootstrap/",
                        data={"frl_access_token": frl_access_token},
                        headers=self._headers(), timeout=30)
        html = r.text or ""
        dest = None
        m = re.search(r'resolvedDestination\\?"?\s*[:=]\s*\\?"([a-z_]+)', html)
        if m:
            dest = m.group(1)
        geo = bool(re.search(r'isGeoGated\\?"?\s*[:=]\s*true', html))
        dm = re.search(r'disclosureText\\?"?\s*[:=]\s*\\?"([^"\\]{1,500})', html)
        vm = re.search(r'disclosureVersion\\?"?\s*[:=]\s*\\?"([^"\\]{1,80})', html)
        self.disclosure = {
            "resolved_destination": dest,
            "is_geo_gated": geo,
            "disclosure_text": dm.group(1) if dm else "",
            "disclosure_version": vm.group(1) if vm else "",
        }
        mid = re.search(r'vmId[\\"]*:[\\"]*([0-9a-fA-F-]{36})', html)
        if mid:
            self.vm_id = mid.group(1)
        if dest == "waitlist" or geo:
            raise LabError("region_waitlist: account registered but geo-gated")
        return self.disclosure

    def accept_tos(self):
        payload = {
            "disclosure_text": self.disclosure.get("disclosure_text", ""),
            "disclosure_version": self.disclosure.get("disclosure_version", ""),
        }
        return self._post(BASE + "/api/hatch/accept-tos", payload, "accept-tos")

    def is_live(self):
        r = self.s.get(BASE + "/api/hatch/invite", headers=self._headers(), timeout=30)
        return r.status_code == 200

    def wake_vm(self):
        if not self.vm_id:
            html = self.open_home()
            m = re.search(r'vmId[\\"]*:[\\"]*([0-9a-fA-F-]{36})', html)
            self.vm_id = m.group(1) if m else None
        payload = {"wake_trigger": "mount", "open_id": str(uuid.uuid4()),
                   "away_ms": 0, "vm_id": self.vm_id}
        self._post(BASE + "/api/hatch/vm/wake", payload, "vm-wake")
        return self.vm_id

    def stateful_sharing(self):
        try:
            return self._post(BASE + "/api/hatch/stateful-sharing", {}, "stateful-sharing")
        except LabError as e:
            log(f"stateful-sharing skipped: {e}")
            return {}

    def redeem(self, code):
        data = self._post(BASE + "/api/hatch/invite-code/redeem",
                          {"code": code}, "redeem")
        status = data.get("redemptionStatus") or data.get("reason") or ""
        return status == "redeemed", status

    def own_code(self):
        data = self._post(BASE + "/api/hatch/invite", {}, "own-code")
        return data.get("code", "")

    def session_cookie(self):
        return cookie_header(self.s)


def random_dob():
    year = random.randint(1985, 2002)
    return f"{year}-{random.randint(1,12):02d}-{random.randint(1,28):02d}"

