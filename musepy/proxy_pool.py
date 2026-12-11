"""Sticky proxy pool with bad-proxy retirement."""
import os
import threading

from .client import log


class ProxyPool:
    """Sticky rotation with bad-proxy retirement (reg-muse-ai semantics)."""

    def __init__(self, pool_file="proxies.txt", bad_file="bad-proxies.txt",
                 max_per_ip=6):
        self.pool_file, self.bad_file = pool_file, bad_file
        self.max_per_ip = max_per_ip
        self.lock = threading.Lock()
        self.bad = set(self._read(bad_file))
        self.lines = [l for l in self._read(pool_file) if l not in self.bad]
        self.used = {}
        self.idx = 0

    @staticmethod
    def _read(path):
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as f:
            return [l.strip() for l in f if l.strip() and not l.startswith("#")]

    @staticmethod
    def to_url(line):
        if line.startswith("http"):
            return line
        parts = line.split(":")
        if len(parts) == 4:
            host, port, user, pw = parts
            return f"http://{user}:{pw}@{host}:{port}"
        return f"http://{line}"

    @staticmethod
    def label(line):
        parts = line.split(":")
        return ":".join(parts[:2]) if len(parts) >= 2 else "proxy"

    def claim(self):
        with self.lock:
            for _ in range(len(self.lines)):
                line = self.lines[self.idx % len(self.lines)]
                self.idx += 1
                if self.used.get(line, 0) < self.max_per_ip:
                    return line
            return None

    def success(self, line):
        with self.lock:
            self.used[line] = self.used.get(line, 0) + 1

    def retire(self, line, reason):
        with self.lock:
            if line in self.lines:
                self.lines.remove(line)
            self.bad.add(line)
            with open(self.bad_file, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        log(f"proxy {self.label(line)} retired: {reason}")

