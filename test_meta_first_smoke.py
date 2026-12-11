"""Offline Meta-first smoke: Muse login path + linked flag, mock network."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import musepy.runner as runner
from musepy.store import Store
from test_onboarding_smoke import FakeSession


def run():
    cfg = {"lang": "ja"}
    store = Store(os.path.join(tempfile.mkdtemp(), "t.db"))
    store.save_meta("meta-lab@example.com", "secret", "labuser")
    fake = FakeSession()
    orig = runner.ProtocolClient
    runner.ProtocolClient = lambda **kw: orig(session=fake, lang=kw.get("lang", "ja"))
    try:
        own = runner.login_muse_with_meta(
            cfg, store, "meta-lab@example.com", mailbox_secret="secret",
            otp_provider=lambda e: "123456")
    finally:
        runner.ProtocolClient = orig
    assert own == "ABC123", own
    row = store.db.execute(
        "SELECT linked_meta FROM accounts WHERE email=?",
        ("meta-lab@example.com",)).fetchone()
    assert row and row[0] == 1, row
    meta = store.db.execute(
        "SELECT muse_status FROM meta_accounts WHERE email=?",
        ("meta-lab@example.com",)).fetchone()
    assert meta and meta[0] == "linked", meta
    print("META-FIRST SMOKE OK", len(fake.calls), "calls")
    return True


if __name__ == "__main__":
    run()
