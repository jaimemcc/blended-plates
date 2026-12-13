import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class PhotoManifestTests(unittest.TestCase):
    def test_write_and_check_use_data_directory_from_other_working_directory(self):
        source = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / "project"
            (project / "stimuli").mkdir(parents=True)
            (project / "data").mkdir()
            shutil.copy2(source / "stimuli" / "photo_manifest.py", project / "stimuli")
            photos = root / "photos"
            photos.mkdir()
            (photos / "example.jpg").write_bytes(b"photo")
            script = project / "stimuli" / "photo_manifest.py"
            for action in ("write", "check"):
                result = subprocess.run(
                    [sys.executable, str(script), action, str(photos)],
                    cwd=root, text=True, capture_output=True, check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((project / "data" / "photo_manifest.csv").is_file())
            self.assertFalse((project / "photo_manifest.csv").exists())
