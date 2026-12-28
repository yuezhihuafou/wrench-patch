"""Command-line entry points for WrenchPatch."""

import argparse
import json
import sys
from contextlib import suppress
from pathlib import Path

from . import scan
from .demo import generate


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"duplicate field: {key}")
        data[key] = value
    return data


def main() -> None:
    parser = argparse.ArgumentParser(prog="python3 -m wrenchpatch")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("scan", help="scan a synthetic JSON reading")
    analyze.add_argument("file", type=Path, metavar="FILE")
    demo = commands.add_parser("demo", help="generate the offline SVG demonstration")
    demo.add_argument("--out", type=Path, required=True, metavar="FILE")
    args = parser.parse_args()
    path = args.file if args.command == "scan" else args.out
    try:
        if args.command == "scan":
            data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_fields)
            output = json.dumps(scan(data), ensure_ascii=False, separators=(",", ":"))
            try:
                print(output, flush=True)
            except OSError as error:
                # A second flush at interpreter shutdown would replace exit 2 with 120.
                with suppress(OSError):
                    sys.stdout.close()
                parser.error(f"stdout: {error}")
        else:
            generate(path)
    except (OSError, ValueError, RecursionError) as error:
        parser.error(f"{path}: {error}")


if __name__ == "__main__":
    main()
