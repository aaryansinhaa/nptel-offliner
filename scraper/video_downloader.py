import logging
import os
import shutil
import subprocess

import requests
import yt_dlp

logger = logging.getLogger("nptel2zim.video_downloader")


class VideoDownloader:
    def __init__(self, session=None):
        self.session = session or requests.Session()

    def optimize_video(self, video_path, max_resolution):
        """
        Re-encodes a downloaded MP4 to respect the requested maximum height.
        If ffmpeg is unavailable, leaves the file untouched so the download can still succeed.
        """
        if not max_resolution:
            return video_path

        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            logger.warning("ffmpeg not found; skipping video optimization.")
            return video_path

        optimized_path = f"{video_path}.optimized.mp4"
        command = [
            ffmpeg,
            "-y",
            "-i",
            video_path,
            "-vf",
            f"scale='if(gt(ih,{max_resolution}),-2,iw)':'if(gt(ih,{max_resolution}),{max_resolution},ih)'",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "copy",
            optimized_path,
        ]

        try:
            subprocess.run(
                command,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            os.replace(optimized_path, video_path)
            logger.info(f"Optimized video to max height {max_resolution}: {video_path}")
        except Exception as exc:
            logger.warning(f"Video optimization failed, keeping original file: {exc}")
            if os.path.exists(optimized_path):
                try:
                    os.remove(optimized_path)
                except OSError:
                    pass

        return video_path

    def download_video(
        self,
        direct_url,
        youtube_id,
        dest_path,
        max_resolution=480,
        s3_client=None,
        course_id=None,
        lesson_id=None,
    ):
        """
        Downloads a video. Checks direct_url first; falls back to youtube_id if direct_url fails.
        Integrates with S3 storage client (kiwixstorage) to cache downloads.
        """
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)

        # Determine S3 Cache Key
        s3_key = None
        if s3_client:
            if youtube_id:
                s3_key = f"videos/{youtube_id}.mp4"
            elif course_id and lesson_id:
                s3_key = f"videos/{course_id}_{lesson_id}.mp4"

        # Try loading from S3 cache
        if s3_client and s3_key:
            try:
                if s3_client.has_object(s3_key):
                    logger.info(
                        f"Retrieving video from S3 optimization cache: {s3_key}"
                    )
                    s3_client.download_file(s3_key, dest_path)
                    return True
                logger.info(f"Video cache miss in S3 for key: {s3_key}")
            except Exception as e:
                logger.warning(
                    f"Failed to check/retrieve from S3 cache: {e}. Proceeding with standard download."
                )

        download_success = False

        # Try direct NPTEL MP4 server first
        if direct_url:
            try:
                logger.info(f"Attempting direct NPTEL download: {direct_url}")
                response = self.session.get(direct_url, stream=True, timeout=30)
                response.raise_for_status()

                with open(dest_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=65536):
                        if chunk:
                            f.write(chunk)
                logger.info(f"Successfully downloaded direct video: {dest_path}")
                # Optimize/Scale direct download if it exceeds max_resolution
                self.optimize_video(dest_path, max_resolution)
                download_success = True
            except Exception as e:
                logger.warning(
                    f"Direct NPTEL video download failed: {e}. Falling back to YouTube."
                )
                if os.path.exists(dest_path):
                    try:
                        os.remove(dest_path)
                    except OSError:
                        pass

        # Fallback to YouTube
        if not download_success and youtube_id:
            logger.info(f"Attempting YouTube download for video ID: {youtube_id}")
            yt_url = f"https://www.youtube.com/watch?v={youtube_id}"

            # Configure yt-dlp options for resolution limits and output path
            # We select standard MP4 containers and merge them
            ydl_opts = {
                "format": f"bestvideo[height<={max_resolution}][ext=mp4]+bestaudio[ext=m4a]/best[height<={max_resolution}][ext=mp4]/best",
                "outtmpl": dest_path.rsplit(".", 1)[0]
                + ".%(ext)s",  # yt-dlp will append correct extension
                "merge_output_format": "mp4",
                "quiet": True,
                "no_warnings": True,
            }

            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([yt_url])

                # Check if file exists (it could have different extension before merging, but we forced mp4)
                actual_path = dest_path.rsplit(".", 1)[0] + ".mp4"
                if os.path.exists(actual_path):
                    if actual_path != dest_path:
                        os.rename(actual_path, dest_path)
                    logger.info(f"Successfully downloaded YouTube video: {dest_path}")
                    download_success = True
                else:
                    logger.error(
                        f"yt-dlp finished but output file not found at {actual_path}"
                    )
            except Exception as e:
                logger.error(f"YouTube download failed: {e}")

        # If download succeeded, upload to S3 cache
        if download_success and s3_client and s3_key:
            try:
                logger.info(
                    f"Uploading downloaded video to S3 optimization cache: {s3_key}"
                )
                s3_client.upload_file(dest_path, s3_key)
            except Exception as e:
                logger.warning(f"Failed to upload video to S3 cache: {e}")

        return download_success
