import json
import logging
import os
import re

from bs4 import BeautifulSoup
from kiwixstorage import KiwixStorage

from scraper.api_client import NptelApiClient
from scraper.video_downloader import VideoDownloader

logger = logging.getLogger("nptel2zim.scraper")


def parse_sveltekit_data(data):
    """
    Parses SvelteKit devalue serialized format.
    """
    if "nodes" not in data or len(data["nodes"]) < 2:
        return None
    node = data["nodes"][1]
    if not node or "data" not in node:
        return None

    values = node["data"]

    def resolve_ref(ref_idx, seen=None):
        if seen is None:
            seen = set()

        if ref_idx in seen:
            return None
        seen.add(ref_idx)

        val = values[ref_idx]

        if isinstance(val, dict):
            return {
                k: (
                    resolve_ref(v, seen.copy())
                    if isinstance(v, int) and 0 <= v < len(values)
                    else v
                )
                for k, v in val.items()
            }
        elif isinstance(val, list):
            return [
                (
                    resolve_ref(v, seen.copy())
                    if isinstance(v, int) and 0 <= v < len(values)
                    else v
                )
                for v in val
            ]
        return val

    resolved = resolve_ref(0)
    return resolved.get("courseOutline") if resolved else None


def extract_gd_file_id(url_or_id):
    if not url_or_id:
        return None
    # If it is a raw ID (no slashes or equal signs)
    if "/" not in url_or_id and "=" not in url_or_id:
        return url_or_id

    # Try /file/d/ID pattern
    d_match = re.search(r"/file/d/([a-zA-Z0-9_-]+)", url_or_id)
    if d_match:
        return d_match.group(1)

    # Try id=ID pattern
    id_match = re.search(r"id=([a-zA-Z0-9_-]+)", url_or_id)
    if id_match:
        return id_match.group(1)

    # Otherwise return as is
    return url_or_id


class NptelScraper:
    def __init__(
        self,
        output_dir,
        cache_dir=None,
        max_resolution=480,
        limit_weeks=None,
        optimization_cache=None,
        use_any_optimized_version=False,
        main_color=None,
        secondary_color=None,
        institute_logo_path=None,
    ):
        self.output_dir = output_dir
        self.max_resolution = max_resolution
        self.limit_weeks = limit_weeks
        self.main_color = main_color
        self.secondary_color = secondary_color
        self.institute_logo_path = institute_logo_path
        self.api_client = NptelApiClient(cache_dir=cache_dir)
        self.video_downloader = VideoDownloader(session=self.api_client.session)

        # Initialize KiwixStorage S3 client for optimization cache
        self.s3_client = None
        if optimization_cache:
            try:
                logger.info("Initializing KiwixStorage S3 client...")
                self.s3_client = KiwixStorage(optimization_cache)
                # Check credentials.
                # kiwixstorage wraps boto3, and check_credentials returns True if authenticates.
                if not self.s3_client.check_credentials():
                    logger.error(
                        "Authentication to KiwixStorage S3 cache failed. S3 caching will be disabled."
                    )
                    self.s3_client = None
                else:
                    logger.info("Successfully connected to KiwixStorage S3 cache.")
            except Exception as e:
                logger.error(
                    f"Failed to initialize S3 connection: {e}. S3 caching will be disabled."
                )
                self.s3_client = None

    def scrape_course(self, course_id, skip_video=False):
        """
        Scrapes an NPTEL course and downloads all assets into the output directory.
        """
        logger.info(f"Starting scrape for course: {course_id}")
        course_dir = os.path.join(self.output_dir, course_id)
        os.makedirs(course_dir, exist_ok=True)

        # 1. Fetch SvelteKit course outline
        outline = None
        try:
            outline_url = f"https://nptel.ac.in/courses/{course_id}/__data.json"
            r = self.api_client.session.get(outline_url)
            r.raise_for_status()
            outline = parse_sveltekit_data(r.json())
        except Exception as e:
            logger.warning(
                f"Failed to fetch outline __data.json directly: {e}. Trying fallback..."
            )

        if not outline:
            # Fallback HTML scraper
            url = f"https://nptel.ac.in/courses/{course_id}"
            r = self.api_client.session.get(url)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            for script in soup.find_all("script"):
                if script.string and "__sveltekit" in script.string:
                    match = re.search(
                        r"data:\s*(\[.*?\])\s*,\s*uses:", script.string, re.DOTALL
                    )
                    if match:
                        try:
                            # Parse SvelteKit node data
                            raw_array = json.loads(match.group(1))
                            mock_data = {
                                "type": "data",
                                "nodes": [None, {"type": "data", "data": raw_array}],
                            }
                            outline = parse_sveltekit_data(mock_data)
                            break
                        except Exception as ex:
                            logger.error(
                                f"Failed to parse script tag JSON fallback: {ex}"
                            )

        if not outline:
            raise ValueError(
                f"Could not extract SvelteKit course outline for course {course_id}"
            )

        logger.info(f"Outline extracted successfully. Title: {outline.get('title')}")

        # 2. Fetch subject details and downloads metadata
        subj_details = self.api_client.fetch_api("subject-details", course_id)["data"]
        downloads_meta = self.api_client.fetch_api("downloads", course_id)["data"]

        # 3. Create subdirectories
        assets_dir = os.path.join(course_dir, "assets")
        videos_dir = os.path.join(course_dir, "videos")
        subtitles_dir = os.path.join(course_dir, "subtitles")
        books_dir = os.path.join(course_dir, "books")

        for d in [assets_dir, videos_dir, subtitles_dir, books_dir]:
            os.makedirs(d, exist_ok=True)

        # 4. Download Syllabus & books
        books_list = []
        syllabus_path = None

        # Syllabus
        if subj_details.get("syllabus_url"):
            try:
                dest = os.path.join(books_dir, "syllabus.pdf")
                self.api_client.download_file(subj_details["syllabus_url"], dest)
                syllabus_path = "books/syllabus.pdf"
            except Exception as e:
                logger.warning(f"Failed to download syllabus: {e}")

        # Books
        books = downloads_meta.get("books", [])
        for book in books:
            if book.get("url"):
                try:
                    # Google Drive link parsing
                    file_id = extract_gd_file_id(book["url"])
                    if file_id:
                        title = book.get("title", "textbook")
                        dest = os.path.join(books_dir, f"textbook_{title}.pdf")
                        self.api_client.download_google_drive_file(file_id, dest)
                        books_list.append(
                            {"title": title, "path": f"books/textbook_{title}.pdf"}
                        )
                except Exception as e:
                    logger.warning(f"Failed to download book {book.get('title')}: {e}")

        # 5. Coordinating Institute Logo
        inst_logo_path = None
        if self.institute_logo_path and os.path.exists(self.institute_logo_path):
            try:
                import shutil

                logger.info(
                    f"Copying local coordinating institute logo from: {self.institute_logo_path}"
                )
                dest = os.path.join(assets_dir, "institute_logo.png")
                shutil.copy2(self.institute_logo_path, dest)
                inst_logo_path = "assets/institute_logo.png"
            except Exception as e:
                logger.warning(f"Failed to copy local institute logo: {e}")
        elif subj_details.get("institute_logo"):
            logo_url = subj_details["institute_logo"]
            # Fix absolute mapping
            if logo_url.startswith("/"):
                logo_url = "https://archive.nptel.ac.in" + logo_url
            try:
                dest = os.path.join(assets_dir, "institute_logo.png")
                self.api_client.download_file(logo_url, dest)
                inst_logo_path = "assets/institute_logo.png"
            except Exception as e:
                logger.warning(f"Failed to download institute logo: {e}")

        # Map downloads video url by lesson id
        direct_video_map = {}
        for dl in downloads_meta.get("course_downloads", []):
            if dl.get("url") and dl.get("lesson_id"):
                direct_video_map[str(dl["lesson_id"])] = dl["url"]

        # Map transcript drive IDs by lesson id
        vtt_drive_map = {}
        for t in downloads_meta.get("transcripts", []):
            if t.get("lesson_id") and t.get("downloads"):
                vtt_drive_map[str(t["lesson_id"])] = {
                    d["language"].lower(): d["url"]
                    for d in t["downloads"]
                    if d.get("url")
                }

        # 6. Process Units (Weeks) and Lessons
        units_list = []
        units = outline.get("units", [])

        if self.limit_weeks:
            logger.info(f"Limiting scrape to first {self.limit_weeks} weeks.")
            units = units[: self.limit_weeks]

        for u_idx, unit in enumerate(units):
            week_id = unit.get("id", u_idx + 1)
            week_name = unit.get("name", f"Week {week_id}")
            logger.info(f"Processing Week: {week_name}")

            lessons_list = []
            lessons = unit.get("lessons", [])
            for l_idx, lesson in enumerate(lessons):
                lesson_id = lesson.get("id", l_idx + 1)
                lesson_name = lesson.get("name", f"Lecture {lesson_id}")
                youtube_id = lesson.get("youtube_id")

                logger.info(f"Processing Lecture: {lesson_name} (YT: {youtube_id})")

                # Video file
                video_rel_path = None
                if not skip_video:
                    video_filename = f"week{week_id}_lesson{lesson_id}.mp4"
                    video_dest = os.path.join(videos_dir, video_filename)
                    direct_url = direct_video_map.get(str(lesson_id))

                    success = self.video_downloader.download_video(
                        direct_url=direct_url,
                        youtube_id=youtube_id,
                        dest_path=video_dest,
                        max_resolution=self.max_resolution,
                        s3_client=self.s3_client,
                        course_id=course_id,
                        lesson_id=lesson_id,
                    )
                    if success:
                        video_rel_path = f"videos/{video_filename}"

                # Subtitles (VTT)
                subtitles_map = {}
                # Query Google Drive IDs from vtt_drive_map
                drive_files = vtt_drive_map.get(str(lesson_id), {})
                # Note: NPTEL stores subtitle Google Drive file IDs directly as string values
                for lang, file_url in drive_files.items():
                    if not file_url:
                        continue
                    # Extract file ID from URL or if it is already a file ID
                    file_id = extract_gd_file_id(file_url)

                    try:
                        vtt_filename = f"week{week_id}_lesson{lesson_id}_{lang}.vtt"
                        vtt_dest = os.path.join(subtitles_dir, vtt_filename)
                        self.api_client.download_google_drive_file(file_id, vtt_dest)
                        subtitles_map[lang] = f"subtitles/{vtt_filename}"
                    except Exception as e:
                        logger.warning(
                            f"Failed to download subtitles for lecture {lesson_id} ({lang}): {e}"
                        )

                lessons_list.append(
                    {
                        "id": lesson_id,
                        "name": lesson_name,
                        "youtube_id": youtube_id,
                        "concepts_covered": lesson.get("concepts_covered", ""),
                        "video_path": video_rel_path,
                        "subtitles": subtitles_map,
                    }
                )

            units_list.append(
                {"id": week_id, "name": week_name, "lessons": lessons_list}
            )

        # 7. Assignments & Quizzes
        assignments = downloads_meta.get("assignments", [])
        if self.limit_weeks and assignments:
            assignments = [
                a for a in assignments if a.get("week_id", 0) <= self.limit_weeks
            ]

        # 8. Create db.json Manifest
        db_manifest = {
            "id": course_id,
            "title": outline.get("title", subj_details.get("title")),
            "professor": outline.get("professor", subj_details.get("professor")),
            "instituteName": outline.get(
                "instituteName", subj_details.get("institutename")
            ),
            "instituteLogo": inst_logo_path,
            "syllabusUrl": syllabus_path,
            "courseAbstract": subj_details.get("course_abstract", ""),
            "units": units_list,
            "books": books_list,
            "assignments": assignments,
            "mainColor": self.main_color,
            "secondaryColor": self.secondary_color,
        }

        db_path = os.path.join(course_dir, "db.json")
        with open(db_path, "w", encoding="utf-8") as f:
            json.dump(db_manifest, f, indent=2, ensure_ascii=False)
        logger.info(f"Database manifest created at: {db_path}")

        # Also write db.js containing window.nptel_db = ...
        js_path = os.path.join(course_dir, "db.js")
        with open(js_path, "w", encoding="utf-8") as f:
            f.write("window.nptel_db = ")
            json.dump(db_manifest, f, indent=2, ensure_ascii=False)
            f.write(";")
        logger.info(f"Database JS created at: {js_path}")

        return db_manifest
