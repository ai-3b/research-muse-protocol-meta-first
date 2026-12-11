"""CLI entry: register / batch / check-all / relogin / cookie-web / smoke."""
import argparse

from example_register import load_config
from musepy.cookie_web import cookie_web
from musepy.runner import (check_cookie, login_muse_with_meta, register_meta_first,
                           register_one, relogin, run_batch)
from musepy.store import Store


def main(argv=None):
    ap = argparse.ArgumentParser(description="AI 3B Research intermediate (Lab only)")
    ap.add_argument("--config", default="config.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("register")
    sub.add_parser("meta-first", help="Meta account first, then Muse login (linked)")
    ml = sub.add_parser("meta-login", help="Muse login for an existing Meta email")
    ml.add_argument("email")
    b = sub.add_parser("batch")
    b.add_argument("count", type=int)
    sub.add_parser("check-all")
    r = sub.add_parser("relogin")
    r.add_argument("email")
    sub.add_parser("cookie-web")
    sub.add_parser("smoke")
    args = ap.parse_args(argv)
    if args.cmd == "smoke":
        import test_runner_smoke
        test_runner_smoke.run()
        return
    cfg = load_config(args.config)
    store = Store(cfg.get("db", "accounts.db"))
    if args.cmd == "meta-first":
        register_meta_first(cfg, store, redeem_code=cfg.get("invite_code", ""))
    elif args.cmd == "meta-login":
        login_muse_with_meta(cfg, store, args.email,
                             redeem_code=cfg.get("invite_code", ""))
    elif args.cmd == "register":
        register_one(cfg, store, redeem_code=cfg.get("invite_code", ""))
    elif args.cmd == "batch":
        run_batch(cfg, args.count)
    elif args.cmd == "check-all":
        for row in store.all():
            print(row["email"], check_cookie(store, row["email"]))
    elif args.cmd == "relogin":
        relogin(cfg, store, args.email)
    elif args.cmd == "cookie-web":
        cookie_web(store, cfg.get("cookie_web_port", 8765))


if __name__ == "__main__":
    main()
