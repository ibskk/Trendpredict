from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from . import db
from .analyze import analyze
from .collect import CollectError, RedditClient, load_jsonl
from .config import Settings
from .images import ImageError, generate_image
from .outfits import build_outfits
from .report import build_snapshot, load_snapshot, write_snapshot
from .site import write_site

log = logging.getLogger("trendpredict")


def cmd_collect(settings: Settings, args: argparse.Namespace) -> int:
    client = RedditClient(settings.reddit_user_agent, settings.reddit_client_id, settings.reddit_client_secret)
    if not client.authenticated:
        log.warning("REDDIT_CLIENT_ID/SECRET not set; using public endpoints, which Reddit rate-limits heavily")
    subreddits = args.subreddit or settings.subreddits
    listings = args.listing or settings.listings
    engine = db.connect(settings.db_url)
    failures = new_total = 0
    with Session(engine) as session:
        for sub in subreddits:
            for listing in listings:
                try:
                    posts = client.fetch(sub, listing, args.limit or settings.posts_per_listing)
                except CollectError as exc:
                    failures += 1
                    log.error("r/%s %s: %s", sub, listing, exc)
                    continue
                new = db.upsert_posts(session, posts)
                new_total += new
                log.info("r/%s %s: %d fetched, %d new", sub, listing, len(posts), new)
        removed = db.prune(session, db.utcnow() - timedelta(days=settings.retention_days))
    log.info("Collected %d new posts; pruned %d past %d-day retention", new_total, removed, settings.retention_days)
    total = len(subreddits) * len(listings)
    return 1 if failures == total else 0


def cmd_import(settings: Settings, args: argparse.Namespace) -> int:
    try:
        posts = load_jsonl(Path(args.path))
    except (CollectError, OSError) as exc:
        log.error("%s", exc)
        return 1
    with Session(db.connect(settings.db_url)) as session:
        new = db.upsert_posts(session, posts)
    log.info("Imported %d posts (%d new)", len(posts), new)
    return 0


def cmd_analyze(settings: Settings, args: argparse.Namespace) -> int:
    as_of = datetime.fromisoformat(args.as_of) if args.as_of else db.utcnow()
    with Session(db.connect(settings.db_url)) as session:
        trends, corpus = analyze(session, as_of, settings.window_days, settings.baseline_days, settings.min_mentions)
    if corpus.recent_posts == 0:
        log.error("No posts in the %d days before %s; run `collect` or `import` first", settings.window_days, as_of)
        return 1
    outfits = build_outfits(trends, corpus, args.outfits)
    if args.images:
        if not settings.openai_api_key:
            log.error("--images requires OPENAI_API_KEY")
            return 1
        for outfit in outfits:
            try:
                path = generate_image(outfit.prompt, settings.asset_dir, settings.openai_api_key,
                                      settings.image_model, settings.image_size)
                outfit.image = path.relative_to(settings.root).as_posix()
            except ImageError as exc:
                log.error("Image for %s failed: %s", outfit.outfit_id, exc)
    snapshot = build_snapshot(trends, corpus, outfits, db.utcnow(), settings.window_days, settings.baseline_days)
    path = write_snapshot(snapshot, settings.snapshot_dir, settings.latest_path)
    log.info("Snapshot written to %s (%d recent posts, %d outfits)", path, corpus.recent_posts, len(outfits))
    return 0


def cmd_build(settings: Settings, args: argparse.Namespace) -> int:
    if not settings.latest_path.exists():
        log.error("%s not found; run `analyze` first", settings.latest_path)
        return 1
    path = write_site(load_snapshot(settings.latest_path), settings.site_path)
    log.info("Site written to %s", path)
    return 0


def cmd_run(settings: Settings, args: argparse.Namespace) -> int:
    for step in (cmd_collect, cmd_analyze, cmd_build):
        if code := step(settings, args):
            return code
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="trendpredict", description="Fashion trend tracking and outfit concepts.")
    p.add_argument("--root", default=".", help="project directory holding data/, assets/ and index.html")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)

    def collect_args(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--subreddit", action="append", help="repeatable; defaults to the configured set")
        sp.add_argument("--listing", action="append", help='"new", "hot", "rising" or "top:<period>"; repeatable')
        sp.add_argument("--limit", type=int, help="max posts per subreddit listing")

    def analyze_args(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--as-of", help="ISO timestamp (UTC) to analyze up to; default now")
        sp.add_argument("--outfits", type=int, default=3)
        sp.add_argument("--images", action="store_true", help="generate outfit images (needs OPENAI_API_KEY)")

    collect_args(sub.add_parser("collect", help="fetch posts from Reddit into the database"))
    sp = sub.add_parser("import", help="load posts from a JSONL file")
    sp.add_argument("path")
    analyze_args(sub.add_parser("analyze", help="score trends, build outfits, write data/latest.json"))
    sub.add_parser("build", help="render index.html from data/latest.json")
    sp = sub.add_parser("run", help="collect, analyze and build")
    collect_args(sp)
    analyze_args(sp)
    return p


COMMANDS = {"collect": cmd_collect, "import": cmd_import, "analyze": cmd_analyze, "build": cmd_build, "run": cmd_run}


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", stream=sys.stderr)
    return COMMANDS[args.command](Settings.from_env(args.root), args)


if __name__ == "__main__":
    sys.exit(main())
