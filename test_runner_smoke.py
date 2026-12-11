"""Offline runner smoke: register_one + store + proxy pool, mock network."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import musepy.runner as runner
from musepy.proxy_pool import ProxyPool
from musepy.store import Store
from test_onboarding_smoke import FakeSession


def run():
    cfg = {"temp_mail": "manual", "email": "lab@example.com", "lang": "ja"}
    store = Store(os.path.join(tempfile.mkdtemp(), "t.db"))
    fake = FakeSession()
    orig = runner.ProtocolClient
    runner.ProtocolClient = lambda **kw: orig(session=fake, lang=kw.get("lang", "ja"))
    try:
        own = runner.register_one(cfg, store, redeem_code="XYZ789",
                                  email="lab@example.com",
                                  otp_provider=lambda e: "123456")
    finally:
        runner.ProtocolClient = orig
    assert own == "ABC123", own
    assert store.get("lab@example.com")["invite_code"] == "ABC123"
    assert ProxyPool.to_url("h:8080:u:p") == "http://u:p@h:8080"
    assert ProxyPool.label("h:8080:u:p") == "h:8080"
    print("RUNNER SMOKE OK", len(fake.calls), "calls")
    return True


if __name__ == "__main__":
    run()
