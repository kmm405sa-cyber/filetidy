from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

CATEGORIES: Dict[str, List[str]] = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".heic"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".md", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
    "Video": [".mp4", ".mkv", ".mov", ".avi", ".wmv", ".webm"],
    "Archives": [".zip", ".tar", ".gz", ".bz2", ".7z", ".rar", ".xz"],
    "Code": [".py", ".js", ".ts", ".html", ".css", ".json", ".xml", ".yml", ".yaml", ".sh", ".ps1", ".go", ".rs", ".java", ".c", ".cpp"],
}

EXT_TO_CATEGORY: Dict[str, str] = {ext: cat for cat, exts in CATEGORIES.items() for ext in exts}
DEFAULT_CATEGORY = "Other"
MANIFEST_NAME = ".filetidy-manifest.json"


@dataclass
class Move:
    src: str
    dst: str

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Move":
        return Move(src=d["src"], dst=d["dst"])


def category_for(path: Path) -> str:
    return EXT_TO_CATEGORY.get(path.suffix.lower(), DEFAULT_CATEGORY)


def date_bucket(path: Path) -> str:
    ts = path.stat().st_mtime
    return datetime.fromtimestamp(ts).strftime("%Y-%m")


def _unique_destination(dst: Path) -> Path:
    """Return a non-conflicting destination by adding a numeric suffix."""
    if not dst.exists():
        return dst
    stem, suffix = dst.stem, dst.suffix
    parent = dst.parent
    i = 1
    while True:
        candidate = parent / f"{stem} ({i}){suffix}"
        if not candidate.exists():
            return candidate
        i += 1


def iter_files(target: Path) -> Iterable[Path]:
    for p in sorted(target.iterdir()):
        if p.is_file() and p.name != MANIFEST_NAME:
            yield p


def plan_moves(target: Path, by: str = "type") -> List[Move]:
    """Compute the list of moves needed to organize `target`.

    Args:
        target: directory to organize.
        by: "type" to group by extension category, "date" to group by YYYY-MM.

    Returns:
        List of Move(src, dst) with absolute string paths.
    """
    if by not in ("type", "date"):
        raise ValueError("by must be 'type' or 'date'")
    target = target.resolve()
    if not target.is_dir():
        raise NotADirectoryError(f"Not a directory: {target}")

    moves: List[Move] = []
    # Track reserved destinations to avoid collisions within the same plan.
    reserved: set[str] = set()
    for p in iter_files(target):
        bucket = category_for(p) if by == "type" else date_bucket(p)
        dest_dir = target / bucket
        dest = dest_dir / p.name
        # Resolve conflicts against both filesystem and other planned moves.
        candidate = dest
        if str(candidate).lower() in reserved or candidate.exists():
            stem, suffix = candidate.stem, candidate.suffix
            i = 1
            while True:
                candidate = dest_dir / f"{stem} ({i}){suffix}"
                if str(candidate).lower() not in reserved and not candidate.exists():
                    break
                i += 1
        # Skip if already in the right place (e.g. re-run inside a bucket).
        if p.parent == dest_dir:
            continue
        reserved.add(str(candidate).lower())
        moves.append(Move(src=str(p), dst=str(candidate)))
    return moves


def ensure_manifest_path(target: Path, manifest: Path | None = None) -> Path:
    target = target.resolve()
    return (manifest.resolve() if manifest else (target / MANIFEST_NAME))


def apply_moves(target: Path, moves: List[Move], manifest: Path | None = None) -> Path:
    """Apply moves and write a manifest for undo. Returns manifest path."""
    target = target.resolve()
    manifest_path = ensure_manifest_path(target, manifest)
    applied: List[Move] = []
    for m in moves:
        src = Path(m.src)
        dst = Path(m.dst)
        if not src.exists():
            # stale plan entry; skip rather than blowing up mid-run
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        final_dst = _unique_destination(dst)
        src.replace(final_dst)
        applied.append(Move(src=str(src), dst=str(final_dst)))
    data = {
        "version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "target": str(target),
        "moves": [m.to_dict() for m in applied],
    }
    manifest_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return manifest_path


def undo_moves(target: Path, manifest: Path | None = None) -> Tuple[int, Path]:
    """Undo moves recorded in the manifest. Returns (count, manifest_path)."""
    manifest_path = ensure_manifest_path(target, manifest)
    if not manifest_path.exists():
        raise FileNotFoundError(f"No manifest found at: {manifest_path}")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    moves = [Move.from_dict(m) for m in data.get("moves", [])]
    restored = 0
    # Undo in reverse order.
    for m in reversed(moves):
        src = Path(m.src)  # original location
        dst = Path(m.dst)  # current location
        if not dst.exists():
            continue
        src.parent.mkdir(parents=True, exist_ok=True)
        final_src = _unique_destination(src)
        dst.replace(final_src)
        restored += 1
    manifest_path.unlink()
    return restored, manifest_path
