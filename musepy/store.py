"""SQLite account/cookie store (lifecycle layer from reg-muse-ai pattern)."""
import sqlite3
import threading

from .client import now_iso


class Store:
    """SQLite account + cookie vault (reg-muse-ai lifecycle, local only)."""

    def __init__(self, path="accounts.db"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.Lock()
        self.db.execute("""CREATE TABLE IF NOT EXISTS accounts(
            email TEXT PRIMARY KEY, mailbox_secret TEXT, cookie TEXT,
            invite_code TEXT, created_at TEXT, last_check TEXT,
            status TEXT, note TEXT)""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS meta_accounts(
            email TEXT PRIMARY KEY, mailbox_secret TEXT, username TEXT,
            created_at TEXT, muse_status TEXT)""")
        cols=[r[1] for r in self.db.execute("PRAGMA table_info(accounts)")]
        if "linked_meta" not in cols:
            self.db.execute("ALTER TABLE accounts ADD COLUMN linked_meta INTEGER DEFAULT 0")
        self.db.commit()

    def save_meta(self, email, secret, username=""):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO meta_accounts VALUES (?,?,?,?,?)",
                            (email, secret, username, now_iso(), "pending"))
            self.db.commit()

    def mark_meta(self, email, muse_status):
        with self.lock:
            self.db.execute("UPDATE meta_accounts SET muse_status=? WHERE email=?",
                            (muse_status, email))
            self.db.commit()

    def save(self, email, secret, cookie, invite_code, note="", linked_meta=0):
        with self.lock:
            self.db.execute(
                "INSERT OR REPLACE INTO accounts"
                "(email,mailbox_secret,cookie,invite_code,created_at,last_check,"
                "status,note,linked_meta) VALUES (?,?,?,?,?,?,?,?,?)",
                (email, secret, cookie, invite_code, now_iso(), "", "unchecked",
                 note, linked_meta))
            self.db.commit()

    def update_cookie(self, email, cookie):
        with self.lock:
            self.db.execute("UPDATE accounts SET cookie=?, last_check=?, status='live' "
                            "WHERE email=?", (cookie, now_iso(), email))
            self.db.commit()

    def mark(self, email, status):
        with self.lock:
            self.db.execute("UPDATE accounts SET status=?, last_check=? WHERE email=?",
                            (status, now_iso(), email))
            self.db.commit()

    def all(self):
        cur = self.db.execute("SELECT email,invite_code,created_at,last_check,status "
                              "FROM accounts ORDER BY created_at")
        return [dict(zip(["email", "invite_code", "created_at", "last_check", "status"], r))
                for r in cur.fetchall()]

    def get(self, email):
        cur = self.db.execute("SELECT email,mailbox_secret,cookie,invite_code "
                              "FROM accounts WHERE email=?", (email,))
        r = cur.fetchone()
        return dict(zip(["email", "mailbox_secret", "cookie", "invite_code"], r)) if r else None

