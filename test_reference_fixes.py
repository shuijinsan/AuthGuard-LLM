import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent / "practice_rebuild"))
from reference_fixes import backup_file, lookup_title, render_notice


class ReferenceFixTests(unittest.TestCase):
    def test_sql_lookup_handles_quotes_and_missing_values(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE catalog (code TEXT, title TEXT)")
            db.execute("INSERT INTO catalog VALUES (?, ?)", ("A'01", "教材"))
            self.assertEqual(lookup_title(db, "A'01"), "教材")
            self.assertIsNone(lookup_title(db, "UNKNOWN"))

    def test_html_preserves_text_and_encodes_special_characters(self):
        self.assertEqual(render_notice("Service notice"), "<p>Service notice</p>")
        self.assertEqual(render_notice("A < B & C"), "<p>A &lt; B &amp; C</p>")

    def test_backup_preserves_contents_and_stays_in_directory(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            source = root / "service record.txt"
            source.write_bytes(b"course record")
            target = backup_file(root, source.name)
            self.assertEqual(target.parent, root)
            self.assertNotEqual(target, source)
            self.assertEqual(target.read_bytes(), source.read_bytes())

    def test_backup_rejects_file_outside_directory(self):
        with TemporaryDirectory() as temp:
            parent = Path(temp)
            root = parent / "data"
            root.mkdir()
            (parent / "other.txt").write_text("other", encoding="utf-8")
            with self.assertRaises(ValueError):
                backup_file(root, "../other.txt")
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
