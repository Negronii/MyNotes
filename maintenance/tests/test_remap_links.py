import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "maintenance/remap-links.py"


def write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class RemapLinksTest(unittest.TestCase):
    def run_script(self, root: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args, "--root", str(root)],
            capture_output=True,
            text=True,
            check=True,
        )

    def test_rewrites_relative_links_and_drops_stale_anchors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            note = write(
                root / "domain/a/reader.md",
                "[old](../old/topic.md#Old%20heading) [kept](https://example.com/x.md) "
                "[mapped](<../old/topic.md#Exact heading>) [local](#Here)\n",
            )
            mapping = write(
                root / "map.tsv",
                "domain/old/topic.md\tdomain/new/topic.md\n"
                "domain/old/topic.md#Exact heading\tdomain/new/topic.md#New heading\n",
            )
            self.run_script(root, str(mapping))
            self.assertEqual(
                note.read_text(encoding="utf-8"),
                "[old](../new/topic.md) [kept](https://example.com/x.md) "
                "[mapped](<../new/topic.md#New heading>) [local](#Here)\n",
            )

    def test_dry_run_and_exclude_leave_files_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = "[x](old.md)\n"
            kept = write(root / "keep/note.md", original)
            skipped = write(root / "skip/note.md", original)
            mapping = write(root / "map.tsv", "keep/old.md\tkeep/new.md\nskip/old.md\tskip/new.md\n")
            result = self.run_script(root, str(mapping), "--dry-run")
            self.assertIn("would change", result.stderr)
            self.assertEqual(kept.read_text(encoding="utf-8"), original)
            self.run_script(root, str(mapping), "--exclude", "skip/")
            self.assertEqual(kept.read_text(encoding="utf-8"), "[x](new.md)\n")
            self.assertEqual(skipped.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
