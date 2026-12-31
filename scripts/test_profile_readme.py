"""Offline checks for GitHub-native README assets and animation timing."""
from pathlib import Path
import re
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets/profile-v2"


class ReadmeAssetsTest(unittest.TestCase):
    def test_all_local_image_references_exist(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        paths = set(re.findall(r'\bassets/profile-v2/[a-z0-9-]+\.(?:png|gif|webp)', readme))
        self.assertGreater(len(paths), 15)
        for ref in paths:
            with self.subTest(asset=ref):
                path = ROOT / ref
                self.assertTrue(path.is_file())
                with Image.open(path) as im:
                    im.verify()

    def test_activity_timing(self):
        from profile_activity import validate_animation
        for theme in ("light", "dark"):
            for ext in ("webp", "gif"):
                with self.subTest(theme=theme, ext=ext):
                    validate_animation(ASSETS / f"activity-{theme}.{ext}")

    def test_native_animation_timing(self):
        names = (
            "intro-light.webp", "intro-dark.webp", "about-visible.webp"
        )
        for name in names:
            with self.subTest(asset=name), Image.open(ASSETS / name) as im:
                durations = []
                for frame in range(im.n_frames):
                    im.seek(frame)
                    im.load()
                    durations.append(im.info["duration"])
                self.assertEqual(im.info.get("loop"), 0)
                self.assertAlmostEqual(im.n_frames * 1000 / sum(durations), 60, delta=0.25)
        for name in ("intro-light.gif", "intro-dark.gif", "hockey-light.gif", "hockey-dark.gif", "about-visible-light.gif", "about-visible-dark.gif", "activity-light.gif", "activity-dark.gif"):
            with self.subTest(asset=name), Image.open(ASSETS / name) as im:
                self.assertGreater(im.n_frames, 1)
                self.assertEqual(im.info.get("loop"), 0)


if __name__ == "__main__":
    unittest.main()
