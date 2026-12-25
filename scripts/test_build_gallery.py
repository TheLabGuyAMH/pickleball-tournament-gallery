"""Check repeat builds against a gallery JPEG without changing any published files."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import ExifTags, Image, ImageOps

from build_gallery import ROOT, prepare_photo, prior_photo_hashes, read


class PhotoBuildTests(unittest.TestCase):
    def setUp(self):
        docs = ROOT / 'docs'
        manifest = docs / 'media-manifest.json'
        self.photo = read(manifest)['photos'][0]
        self.digest = prior_photo_hashes(manifest)[self.photo['filename']]
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / self.photo['filename']
        shutil.copyfile(docs / self.photo['full'], self.source)
        # Give every potential writer a disposable target, even if freshness checks regress.
        def local_copy(path):
            return Path(shutil.copyfile(path, self.source.parent / path.name))

        preview = docs / self.photo['preview']
        self.previews = {size: local_copy(preview.with_name(f"photo-{self.photo['id']:02d}-{size}.webp"))
                         for size in (480, 960, 2048)}
        self.web = local_copy(docs / self.photo['web'])
        earliest = min(p.stat().st_mtime_ns for p in [*self.previews.values(), self.web])
        os.utime(self.source, ns=(earliest, earliest))

    def test_unchanged_jpeg_uses_header_with_all_exif_orientations(self):
        with Image.open(self.source) as original:
            size = original.size
        with patch.object(ImageOps, 'exif_transpose', side_effect=AssertionError('decoded current JPEG')):
            for orientation in range(1, 9):
                with self.subTest(orientation=orientation), patch.object(
                    Image.Image, 'getexif', return_value={ExifTags.Base.Orientation: orientation}
                ):
                    actual = prepare_photo(self.source, self.previews, self.web, self.digest)
                    self.assertEqual(actual, size[::-1] if orientation >= 5 else size)

    def test_no_previous_build_or_hash_mismatch_requires_decode(self):
        absent = prior_photo_hashes(self.source.parent / 'missing.json')
        for digest in (absent.get(self.source.name), '0' * 64):
            with self.subTest(digest=digest), patch.object(ImageOps, 'exif_transpose', wraps=ImageOps.exif_transpose) as decode:
                size = prepare_photo(self.source, self.previews, self.web, digest)
                self.assertEqual(size, (self.photo['width'], self.photo['height']))
                decode.assert_called_once()

    def test_only_missing_or_stale_variants_are_written(self):
        # Capture intended writes without encoding images or touching the gallery.
        missing = self.source.parent / 'missing.webp'
        stale = self.source.parent / 'stale.jpg'
        shutil.copyfile(self.web, stale)
        earlier = self.source.stat().st_mtime_ns - 2_000_000_000
        os.utime(stale, ns=(earlier, earlier))
        for previews, web, target in [
            ({**self.previews, 480: missing}, self.web, missing),
            (self.previews, stale, stale),
        ]:
            with self.subTest(target=target), patch.object(ImageOps, 'exif_transpose') as decode:
                image = Mock(info={}, size=(self.photo['width'], self.photo['height']))
                image.convert.return_value = image
                decode.return_value = image
                prepare_photo(self.source, previews, web, self.digest)
                decode.assert_called_once()
                image.copy.return_value.save.assert_called_once()
                self.assertEqual(image.copy.return_value.save.call_args.args[0], target)


if __name__ == '__main__':
    unittest.main()
