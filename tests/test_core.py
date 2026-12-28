import json
import os
import tempfile
import unittest
from pathlib import Path

from filetidy.core import plan_moves, apply_moves, undo_moves, category_for, MANIFEST_NAME


def touch(path: Path, content: str = "x") -> Path:
    path.write_text(content, encoding="utf-8")
    return path


class TestCategory(unittest.TestCase):
    def test_known_extensions(self):
        self.assertEqual(category_for(Path("photo.JPG")), "Images")
        self.assertEqual(category_for(Path("doc.PDF")), "Documents")
        self.assertEqual(category_for(Path("song.mp3")), "Audio")
        self.assertEqual(category_for(Path("movie.mkv")), "Video")
        self.assertEqual(category_for(Path("archive.zip")), "Archives")
        self.assertEqual(category_for(Path("script.py")), "Code")

    def test_unknown_extension(self):
        self.assertEqual(category_for(Path("mystery.xyz")), "Other")
        self.assertEqual(category_for(Path("noext")), "Other")


class TestPlanAndApply(unittest.TestCase):
    def test_plan_by_type(self):
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            touch(t / "a.jpg")
            touch(t / "b.pdf")
            touch(t / "c.xyz")
            moves = plan_moves(t, by="type")
            self.assertEqual(len(moves), 3)
            dests = sorted(Path(m.dst).parent.name for m in moves)
            self.assertEqual(dests, ["Documents", "Images", "Other"])

    def test_plan_by_date(self):
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            p = touch(t / "a.txt")
            # set a known mtime: 2024-05-10
            ts = 1715299200  # 2024-05-10 UTC
            os.utime(p, (ts, ts))
            moves = plan_moves(t, by="date")
            self.assertEqual(len(moves), 1)
            self.assertIn("2024-05", moves[0].dst)

    def test_apply_and_undo(self):
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            touch(t / "a.jpg", "img")
            touch(t / "b.pdf", "doc")
            moves = plan_moves(t, by="type")
            manifest = apply_moves(t, moves)
            self.assertTrue(Path(manifest).exists())
            self.assertTrue((t / "Images" / "a.jpg").exists())
            self.assertTrue((t / "Documents" / "b.pdf").exists())
            self.assertFalse((t / "a.jpg").exists())

            # manifest contents
            data = json.loads(Path(manifest).read_text(encoding="utf-8"))
            self.assertEqual(len(data["moves"]), 2)

            restored, mp = undo_moves(t)
            self.assertEqual(restored, 2)
            self.assertTrue((t / "a.jpg").exists())
            self.assertTrue((t / "b.pdf").exists())
            self.assertFalse(Path(mp).exists())

    def test_conflict_gets_suffix(self):
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            # file to move
            touch(t / "a.jpg", "new")
            # existing file at destination
            img_dir = t / "Images"
            img_dir.mkdir()
            touch(img_dir / "a.jpg", "old")
            moves = plan_moves(t, by="type")
            self.assertEqual(len(moves), 1)
            self.assertTrue(moves[0].dst.endswith("a (1).jpg"))
            apply_moves(t, moves)
            self.assertEqual((img_dir / "a.jpg").read_text(encoding="utf-8"), "old")
            self.assertEqual((img_dir / "a (1).jpg").read_text(encoding="utf-8"), "new")

    def test_noop_when_already_tidy(self):
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            # Put a file already inside its category folder under target? 
            # Our plan only looks at top-level files, so subfolders are ignored.
            img_dir = t / "Images"
            img_dir.mkdir()
            touch(img_dir / "a.jpg")
            moves = plan_moves(t, by="type")
            self.assertEqual(moves, [])

    def test_invalid_by(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                plan_moves(Path(td), by="nope")

    def test_undo_without_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(FileNotFoundError):
                undo_moves(Path(td))


if __name__ == "__main__":
    unittest.main()
