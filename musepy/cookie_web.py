"""Localhost cookie dashboard (127.0.0.1 only)."""
from .client import log
from .runner import check_cookie


def cookie_web(store, port=8765):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from urllib.parse import parse_qs, urlparse

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/check":
                email = parse_qs(u.query).get("email", [""])[0]
                if email:
                    check_cookie(store, email)
                self.send_response(302)
                self.send_header("Location", "/")
                self.end_headers()
                return
            rows = "".join(
                f"<tr><td>{r['email']}</td><td>{r['status']}</td>"
                f"<td>{r['created_at']}</td><td>{r['last_check']}</td>"
                f"<td>{'yes' if r['invite_code'] else 'no'}</td>"
                f"<td><a href='/check?email={r['email']}'>Check</a></td></tr>"
                for r in store.all())
            body = ("<meta charset=utf-8><title>Lab cookie store</title>"
                    "<h2>Lab cookie store (localhost only)</h2>"
                    "<table border=1 cellspacing=0 cellpadding=6><tr><th>Email</th>"
                    "<th>Status</th><th>Created</th><th>Last check</th>"
                    f"<th>Invite</th><th></th></tr>{rows}</table>").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)

    log(f"cookie dashboard http://127.0.0.1:{port} (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", port), H).serve_forever()

