import os
import tempfile
import shutil
import unittest
from unittest.mock import MagicMock
from scraper.api_client import NptelApiClient

class TestApiClient(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.client = NptelApiClient(cache_dir=self.test_dir)

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_fetch_api_caching(self):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {"title": "Test Course"}}
        
        self.client.session.get = MagicMock(return_value=mock_response)
        
        # 1. Fetch first time (should hit network and write cache)
        data = self.client.fetch_api("subject-details", "123", use_cache=True)
        self.assertEqual(data["data"]["title"], "Test Course")
        self.client.session.get.assert_called_once()
        
        # Verify cache file is written
        cache_file = os.path.join(self.test_dir, "123_subject-details.json")
        self.assertTrue(os.path.exists(cache_file))
        
        # 2. Reset mock and fetch again (should hit cache, no network call)
        self.client.session.get.reset_mock()
        data_cached = self.client.fetch_api("subject-details", "123", use_cache=True)
        self.assertEqual(data_cached["data"]["title"], "Test Course")
        self.client.session.get.assert_not_called()

    def test_download_google_drive_file(self):
        from unittest.mock import patch
        dest_path = os.path.join(self.test_dir, "test.pdf")
        
        def mock_gdown_download(id, output, quiet):
            with open(output, "w") as f:
                f.write("mock content")
            return output

        with patch("gdown.download", side_effect=mock_gdown_download) as mock_download:
            res = self.client.download_google_drive_file("some_id", dest_path)
            self.assertEqual(res, dest_path)
            self.assertTrue(os.path.exists(dest_path))
            mock_download.assert_called_once_with(id="some_id", output=dest_path, quiet=True)

if __name__ == "__main__":
    unittest.main()
