import json
import logging
import os

import requests

logger = logging.getLogger("nptel2zim.api_client")


class NptelApiClient:
    def __init__(self, cache_dir=None):
        self.cache_dir = cache_dir
        if cache_dir:
            os.makedirs(cache_dir, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36",
                "Referer": "https://nptel.ac.in/",
                "Origin": "https://nptel.ac.in",
            }
        )

    def _get_cached_path(self, endpoint_name, course_id):
        if not self.cache_dir:
            return None
        return os.path.join(self.cache_dir, f"{course_id}_{endpoint_name}.json")

    def fetch_api(self, endpoint_name, course_id, use_cache=True):
        """
        Fetches data from an NPTEL API endpoint.
        Supported endpoint_names: 'subject-details', 'downloads', 'ta', 'topper', 'certificate-type', 'stats'
        """
        if use_cache:
            cache_path = self._get_cached_path(endpoint_name, course_id)
            if cache_path and os.path.exists(cache_path):
                try:
                    with open(cache_path, "r", encoding="utf-8") as f:
                        return json.load(f)
                except Exception as e:
                    logger.warning(
                        f"Failed to read cache for {endpoint_name} / {course_id}: {e}"
                    )

        url = f"https://nptel.ac.in/api/{endpoint_name}/{course_id}"
        logger.info(f"Fetching API: {url}")

        response = self.session.get(url)
        response.raise_for_status()
        data = response.json()

        # Cache the response
        if use_cache and self.cache_dir:
            cache_path = self._get_cached_path(endpoint_name, course_id)
            if cache_path:
                try:
                    with open(cache_path, "w", encoding="utf-8") as f:
                        json.dump(data, f, indent=2, ensure_ascii=False)
                except Exception as e:
                    logger.warning(
                        f"Failed to write cache for {endpoint_name} / {course_id}: {e}"
                    )

        return data

    def download_google_drive_file(self, file_id, dest_path):
        """
        Downloads a publicly shared Google Drive file using gdown.
        """
        logger.info(f"Downloading Google Drive file {file_id} to {dest_path}")
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        import gdown

        try:
            res = gdown.download(id=file_id, output=dest_path, quiet=True)  # type: ignore
            if not res or not os.path.exists(dest_path):
                raise ValueError(f"gdown returned invalid result: {res}")
            logger.info(f"Successfully downloaded GDrive file: {dest_path}")
            return dest_path
        except Exception as e:
            logger.error(f"gdown failed to download Google Drive file {file_id}: {e}")
            raise e

    def download_file(self, url, dest_path):
        """
        Downloads a generic file from a URL.
        """
        logger.info(f"Downloading file {url} to {dest_path}")
        response = self.session.get(url, stream=True)
        response.raise_for_status()

        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        logger.info(f"Successfully downloaded file: {dest_path}")
        return dest_path
