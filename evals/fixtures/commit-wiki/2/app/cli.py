"""Command line: summarise a feed file."""
import argparse
import json
import sys

from .cache import Cache

CACHE = Cache()


def load(path: str) -> list[tuple[str, str]]:
    """A feed file has one item per line: ISO timestamp, a tab, the title."""
    with open(path, encoding="utf-8") as handle:
        return [tuple(line.rstrip("\n").split("\t", 1)) for line in handle if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="feedcache", description="Summarise a feed file.")
    parser.add_argument("path", help="feed file to read")
    parser.add_argument("--output", choices=["json", "text"], default="text", help="output format")
    parser.add_argument("--limit", type=int, default=3, help="how many of the newest titles to show")
    parser.add_argument("--no-cache", action="store_true", help="read the file even if it is cached")
    args = parser.parse_args(argv)
    items = None if args.no_cache else CACHE.get(args.path)
    if items is None:
        items = sorted(load(args.path), reverse=True)
        CACHE.put(args.path, items)
    newest = [title for _, title in items[: args.limit]]
    if args.output == "json":
        print(json.dumps({"items": len(items), "newest": newest}))
    else:
        print(f"{len(items)} items; newest: " + "; ".join(newest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
