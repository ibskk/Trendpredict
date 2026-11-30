"""Write data/latest_signals.json. Use --offline to skip the network."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from trendpredict.pipeline import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect public fashion signals.")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use checked-in samples and do not call the network.",
    )
    parser.add_argument(
        "--out",
        default="data/latest_signals.json",
        help="Where to write the report.",
    )
    args = parser.parse_args()
    report = run(offline=True if args.offline else None)
    destination = Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    live = sum(1 for signal in report["signals"] if signal["mode"] == "live")
    sample = sum(1 for signal in report["signals"] if signal["mode"] == "sample")
    print(f"wrote {destination} ({live} live, {sample} sample)")


if __name__ == "__main__":
    main()
