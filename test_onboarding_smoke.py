"""Offline onboarding smoke: protocol client wiring, mock network."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from musepy.client import ProtocolClient


class Resp:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code, self._p, self.text = status, payload or {}, text

    def json(self):
        return self._p


class FakeSession:
    def __init__(self):
        self.calls = []
        self.cookies = type("C", (), {"get_dict": lambda s: {"hatch_sess": "x" * 40}})()

    def get(self, url, **kw):
        self.calls.append(("GET", url))
        if url.endswith("/api/hatch/invite"):
            return Resp(200, {"ok": True})
        return Resp(200, {}, 'vmId":"123e4567-e89b-12d3-a456-426614174000"')

    def post(self, url, json=None, data=None, **kw):
        self.calls.append(("POST", url))
        if url.endswith("/restart"):
            assert json == {"resume": False}
            return Resp(201, {"csrf_token": "csrf-test"})
        if url.endswith("/confirm-otp"):
            assert json["supports_muse_link_transparency"] is True
            return Resp(200, {"registration_state": "completion_required",
                              "tos": {"content_version": "v-test"}})
        if url.endswith("/register-completion"):
            return Resp(200, {"auth_meta_session": {
                "frl_access_token": "tok-test", "frl_account_id": "1"}})
        if url.endswith("/bootstrap/"):
            return Resp(200, {}, 'resolvedDestination":"home" '
                                 'disclosureVersion":"HATCH_ROW_v0" '
                                 'vmId":"123e4567-e89b-12d3-a456-426614174000"')
        if url.endswith("/invite-code/redeem"):
            return Resp(200, {"redemptionStatus": "redeemed"})
        if url.endswith("/api/hatch/invite"):
            return Resp(200, {"code": "ABC123"})
        return Resp(200, {})


def run():
    fake = FakeSession()
    c = ProtocolClient(session=fake, lang="ja")
    c.open_home()
    c.restart()
    c.send_otp("lab@example.com")
    confirm = c.confirm_otp("123456")
    data = c.register_completion("1993-11-14", "Lab", "Research",
                                 confirm["tos"]["content_version"])
    onboarding = c.activate_session(
        data["auth_meta_session"]["frl_access_token"])
    assert onboarding["resolved_destination"] == "home"
    c.accept_tos()
    assert c.is_live()
    assert c.wake_vm()
    c.stateful_sharing()
    ok, reason = c.redeem("XYZ789")
    assert ok and reason == "redeemed"
    assert c.own_code() == "ABC123"
    print("ONBOARDING SMOKE OK", len(fake.calls), "calls")
    return fake


if __name__ == "__main__":
    run()
