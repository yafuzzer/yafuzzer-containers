from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import unittest

from update_packages import update


class PinUpdates(unittest.TestCase):
    def test_both_architectures(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            shutil.copy("Dockerfile", root)
            shutil.copytree("packages", root / "packages")

            def query(image, names):
                self.assertTrue(image.startswith("debian:trixie-slim@sha256:"))
                return "\n".join(f"{name}=1.0" + ("+b1" if name.endswith(":arm64") else "")
                                 for name in names)
            update(root, query)
            self.assertIn("make=1.0 ca-certificates=1.0 &&", (root / "Dockerfile").read_text())
            self.assertIn("gcc=1.0\n", (root / "packages/cpp.amd64").read_text())
            self.assertIn("gcc=1.0+b1\n", (root / "packages/cpp.arm64").read_text())
            with self.assertRaises(ValueError):
                update(root, lambda image, names: query(image, names).replace("=1.0", "=(none)"))
            self.assertIn("gcc=1.0+b1\n", (root / "packages/cpp.arm64").read_text())
