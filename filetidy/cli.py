from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import plan_moves, apply_moves, undo_moves, MANIFEST_NAME


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="filetidy",
        description="Safely organize a folder by file type or date (dry-run by default).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    def add_common(sp: argparse.ArgumentParser, include_by: bool = True) -> None:
        sp.add_argument("folder", help="Target folder to organize")
        if include_by:
            sp.add_argument("--by", choices=["type", "date"], default="type", help="Grouping strategy (default: type)")
        sp.add_argument("--manifest", default=None, help=f"Manifest path (default: <folder>/{MANIFEST_NAME})")

    sp_plan = sub.add_parser("plan", help="Preview the moves without changing anything")
    add_common(sp_plan, include_by=True)

    sp_run = sub.add_parser("run", help="Organize the folder and write an undo manifest")
    add_common(sp_run, include_by=True)

    sp_undo = sub.add_parser("undo", help="Undo a previous run using the manifest")
    add_common(sp_undo, include_by=False)

    return p


def _print_plan(moves, target: Path) -> None:
    if not moves:
        print(f"Nothing to do. '{target}' is already tidy.")
        return
    print(f"PLAN (dry-run) — {len(moves)} file(s) would be moved:")
    for m in moves:
        src = Path(m.src)
        dst = Path(m.dst)
        # show paths relative to target for readability
        try:
            dst_show = dst.relative_to(target)
        except ValueError:
            dst_show = dst
        print(f"  {src.name:<30} -> {dst_show}")
    print("No files were moved. Re-run with 'run' to apply.")


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    target = Path(args.folder).expanduser().resolve()
    manifest = Path(args.manifest).expanduser().resolve() if args.manifest else None

    try:
        if args.command == "plan":
            moves = plan_moves(target, by=args.by)
            _print_plan(moves, target)
            return 0

        if args.command == "run":
            moves = plan_moves(target, by=args.by)
            if not moves:
                print(f"Nothing to do. '{target}' is already tidy.")
                return 0
            # Show plan then apply.
            _print_plan(moves, target)
            manifest_path = apply_moves(target, moves, manifest=manifest)
            print(f"\nApplied {len(moves)} move(s). Manifest written to: {manifest_path}")
            print(f"To undo: filetidy undo \"{target}\"")
            return 0

        if args.command == "undo":
            count, manifest_path = undo_moves(target, manifest=manifest)
            print(f"Restored {count} file(s). Removed manifest: {manifest_path}")
            return 0

    except (FileNotFoundError, NotADirectoryError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
