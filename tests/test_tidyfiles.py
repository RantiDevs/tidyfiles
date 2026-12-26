import tempfile
import unittest
from pathlib import Path

import tidyfiles


class TidyFilesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def write(self, name, text="x"):
        path = self.folder / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
        return path

    def test_preview_moves_nothing(self):
        photo = self.write("a.JPG")
        self.assertEqual(tidyfiles.plan(self.folder)[0][1], self.folder / "Images" / "a.JPG")
        self.assertTrue(photo.exists())

    def test_sort_then_undo(self):
        self.write("a.jpg")
        self.write("notes.txt")
        tidyfiles.apply_moves(self.folder, tidyfiles.plan(self.folder))
        self.assertTrue((self.folder / "Documents" / "notes.txt").exists())
        self.assertEqual(tidyfiles.undo(self.folder), (2, []))
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["a.jpg", "notes.txt"])

    def test_never_overwrites(self):
        self.write("Images/a.jpg", "old")
        self.write("a.jpg", "new")
        tidyfiles.apply_moves(self.folder, tidyfiles.plan(self.folder))
        self.assertEqual((self.folder / "Images" / "a.jpg").read_text(), "old")
        self.assertEqual((self.folder / "Images" / "a (1).jpg").read_text(), "new")

    def test_second_run_keeps_the_first_log(self):
        self.write("a.jpg")
        tidyfiles.apply_moves(self.folder, tidyfiles.plan(self.folder))
        self.write("b.jpg")
        with self.assertRaises(RuntimeError):
            tidyfiles.apply_moves(self.folder, tidyfiles.plan(self.folder))

    def test_undo_keeps_what_it_cannot_restore(self):
        self.write("a.jpg", "first")
        tidyfiles.apply_moves(self.folder, tidyfiles.plan(self.folder))
        self.write("a.jpg", "second")
        restored, left = tidyfiles.undo(self.folder)
        self.assertEqual((restored, len(left)), (0, 1))
        self.assertTrue((self.folder / tidyfiles.LOG_NAME).exists())

    def test_finds_duplicates_by_content(self):
        self.write("a.txt", "same")
        self.write("sub/b.txt", "same")
        self.write("c.txt", "diff")
        groups = tidyfiles.duplicates(self.folder)
        self.assertEqual([[p.name for p in g] for g in groups], [["a.txt", "b.txt"]])


if __name__ == "__main__":
    unittest.main()
