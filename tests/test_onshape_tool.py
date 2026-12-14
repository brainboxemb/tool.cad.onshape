import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from onshape_tool import inventory, validate_image, validate_url


class Tests(unittest.TestCase):
    def test_links(self):
        for kind in ("w", "v"):
            url = f"https://cad.onshape.com/documents/{'a'*24}/{kind}/{'b'*24}/e/{'c'*24}"
            self.assertEqual(validate_url(url), url)
            for bad in (url+"?x=1", url+"#foo", url.replace("cad.onshape.com", "example.com"), url[:-1], url.replace("https:", "http:")):
                with self.assertRaises(ValueError):
                    validate_url(bad)

    def test_digest(self):
        image = "ghcr.io/dutchman-cad/dutchman@sha256:" + "a"*64
        self.assertEqual(validate_image(image), image)
        for bad in ("ghcr.io/dutchman-cad/dutchman:latest", image[:-1], image.replace("dutchman-cad", "example")):
            with self.assertRaises(ValueError):
                validate_image(bad)

    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.onshape-bundle"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("manifest.json", json.dumps({"schema": "dutchman.onshape-bundle/1"}))
                archive.writestr("partstudios/sample/features.json", json.dumps({"features": [
                    {"message": {"featureType": "newSketch"}},
                    {"message": {"featureType": "extrude"}},
                    {"message": {"featureType": "extrude"}},
                ]}))
                archive.writestr("partstudios/sample/export.step", "synthetic placeholder")
            result = inventory(path)
            self.assertEqual(result["part_studios"], [{"feature_count": 3, "feature_types": {"extrude": 2, "newSketch": 1}}])
            self.assertEqual(result["step_files"], 1)
            self.assertEqual(len(result["sha256"]), 64)

    def test_unsafe_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.onshape-bundle"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("manifest.json", "{}")
                archive.writestr("../outside", "invalid")
            with self.assertRaises(ValueError):
                inventory(path)


if __name__ == "__main__":
    unittest.main()
