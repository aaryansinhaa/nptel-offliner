import os
import tempfile
import unittest
from unittest.mock import patch

from scraper.video_downloader import VideoDownloader


class TestVideoDownloader(unittest.TestCase):
    def test_optimize_video_no_ffmpeg_is_noop(self):
        downloader = VideoDownloader()

        with tempfile.TemporaryDirectory() as temp_dir:
            video_path = os.path.join(temp_dir, "sample.mp4")
            with open(video_path, "wb") as handle:
                handle.write(b"video")

            with patch("scraper.video_downloader.shutil.which", return_value=None):
                result = downloader.optimize_video(video_path, 480)

            self.assertEqual(result, video_path)
            self.assertTrue(os.path.exists(video_path))

    def test_optimize_video_skips_when_resolution_missing(self):
        downloader = VideoDownloader()

        with tempfile.TemporaryDirectory() as temp_dir:
            video_path = os.path.join(temp_dir, "sample.mp4")
            with open(video_path, "wb") as handle:
                handle.write(b"video")

            result = downloader.optimize_video(video_path, None)

            self.assertEqual(result, video_path)
            self.assertTrue(os.path.exists(video_path))


if __name__ == "__main__":
    unittest.main()
