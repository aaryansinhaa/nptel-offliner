import logging
import os
import re
import shutil
import sys

import click

from scraper.scraper import NptelScraper
from scraper.zim_generator import ZimGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("nptel2zim.cli")


def extract_course_id(url_or_id):
    """
    Extracts the numerical course ID from an NPTEL URL or returns it directly if it's already an ID.
    e.g. https://nptel.ac.in/courses/106106182 -> 106106182
    """
    match = re.search(r"courses/(\d+)", url_or_id)
    if match:
        return match.group(1)
    if url_or_id.isdigit():
        return url_or_id
    raise ValueError(f"Invalid NPTEL URL or course ID: {url_or_id}")


def copy_ui_dist(ui_dist_dir, dest_dir):
    """
    Copies the built Vue frontend assets into the course directory.
    """
    if not os.path.exists(ui_dist_dir):
        raise FileNotFoundError(
            f"Vue build directory not found at {ui_dist_dir}. "
            "Please build the UI first using 'npm run build' inside the 'zimui' folder."
        )
    logger.info(f"Copying Vue UI assets from {ui_dist_dir} to {dest_dir}")

    # Walk and copy files
    for root, _, files in os.walk(ui_dist_dir):
        for file in files:
            src_file = os.path.join(root, file)
            rel_path = os.path.relpath(src_file, ui_dist_dir)
            dest_file = os.path.join(dest_dir, rel_path)

            os.makedirs(os.path.dirname(dest_file), exist_ok=True)
            shutil.copy2(src_file, dest_file)


@click.command()
@click.option(
    "--url",
    "-u",
    required=True,
    help="NPTEL course URL (e.g. https://nptel.ac.in/courses/106106182)",
)
@click.option(
    "--output",
    "-o",
    default=None,
    help="Path to the output ZIM file (e.g. output/joy_of_python.zim)",
)
@click.option(
    "--skip-video",
    is_flag=True,
    help="Skip downloading video files (useful for fast testing)",
)
@click.option(
    "--limit-weeks",
    type=click.IntRange(min=1),
    default=None,
    help="Limit downloads to the first N weeks",
)
@click.option(
    "--max-resolution",
    "--resolution",
    type=click.IntRange(min=144, max=1080),
    default=480,
    help="Max video resolution (e.g. 480 or 720, default: 480)",
)
@click.option(
    "--optimization-cache", default=None, help="S3 storage URL for video caching"
)
@click.option(
    "--use-any-optimized-version",
    is_flag=True,
    help="Use cached version if present regardless of version updates",
)
@click.option("--title", default=None, help="Custom ZIM catalog title")
@click.option(
    "--description",
    default=None,
    help="Custom ZIM catalog description (up to 80 chars)",
)
@click.option(
    "--long-description", default=None, help="Custom ZIM catalog long description"
)
@click.option("--creator", default=None, help="Name of content creator/professor")
@click.option(
    "--publisher", default="openZIM", help="Publisher metadata name (default: openZIM)"
)
@click.option(
    "--language", default="eng", help="ISO language code of content (default: eng)"
)
@click.option("--tags", default=None, help="Comma-separated tags for ZIM catalog")
@click.option(
    "--profile",
    type=click.Path(exists=True, file_okay=True, dir_okay=False),
    default=None,
    help="Path to profile image for catalog illustration",
)
@click.option(
    "--institute-logo",
    type=click.Path(exists=True, file_okay=True, dir_okay=False),
    default=None,
    help="Path to coordinating institute logo image file",
)
@click.option(
    "--main-color",
    default=None,
    help="Primary theme color override hex code (e.g. #242f4c)",
)
@click.option(
    "--secondary-color",
    default=None,
    help="Secondary theme color override hex code (e.g. #3f8cff)",
)
@click.option(
    "--concurrency",
    type=click.IntRange(min=1),
    default=1,
    help="Number of concurrent downloads threads (default: 1)",
)
def main(
    url,
    output,
    skip_video,
    limit_weeks,
    max_resolution,
    optimization_cache,
    use_any_optimized_version,
    title,
    description,
    long_description,
    creator,
    publisher,
    language,
    tags,
    profile,
    institute_logo,
    main_color,
    secondary_color,
    concurrency,
):
    """
    Scrapes an NPTEL course and compiles it into a Kiwix-compatible ZIM file.
    """
    try:
        course_id = extract_course_id(url)
    except Exception as e:
        logger.error(e)
        sys.exit(1)

    logger.info(f"Initialized scraping for course ID: {course_id}")

    # Establish build paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ui_dist = os.path.join(base_dir, "zimui", "dist")

    build_dir = os.path.join(base_dir, "output", "build", course_id)
    cache_dir = os.path.join(base_dir, "output", "cache")

    # Cleanup any previous build directory
    if os.path.exists(build_dir):
        shutil.rmtree(build_dir)

    try:
        # 1. Run core scraper to download outline, media, and manifest db.json
        scraper = NptelScraper(
            output_dir=os.path.dirname(build_dir),
            cache_dir=cache_dir,
            max_resolution=max_resolution,
            limit_weeks=limit_weeks,
            optimization_cache=optimization_cache,
            use_any_optimized_version=use_any_optimized_version,
            main_color=main_color,
            secondary_color=secondary_color,
            institute_logo_path=institute_logo,
        )

        db_manifest = scraper.scrape_course(course_id, skip_video=skip_video)

        # 2. Copy compiled Vue UI files
        copy_ui_dist(ui_dist, build_dir)

        # 3. Establish output file path
        if not output:
            safe_title = re.sub(r"[^a-zA-Z0-9_-]", "_", db_manifest["title"]).lower()
            output = os.path.join(base_dir, "output", f"{safe_title}.zim")

        # 4. Package into ZIM archive using python-libzim
        generator = ZimGenerator()

        # Override metadata if provided
        zim_title = title or db_manifest["title"]
        zim_description = description or db_manifest["courseAbstract"]
        if zim_description and len(zim_description) > 80:
            # Truncate description for catalog short description (80 char limit)
            zim_description = zim_description[:77] + "..."

        zim_creator = creator or db_manifest["professor"] or "NPTEL"

        generator.create_zim(
            src_dir=build_dir,
            output_zim_path=output,
            title=zim_title,
            description=zim_description,
            creator_name=zim_creator,
            language=language,
            publisher=publisher,
            profile_path=profile,
        )

        logger.info(f"ZIM packaging complete! File saved to: {output}")

    except Exception as e:
        logger.exception(f"Scraper execution failed: {e}")
        sys.exit(1)

    finally:
        # Clean up temporary build files
        if os.path.exists(build_dir):
            try:
                shutil.rmtree(build_dir)
                # If build folder is empty, remove it too
                parent = os.path.dirname(build_dir)
                if len(os.listdir(parent)) == 0:
                    os.rmdir(parent)
            except Exception as e:
                logger.warning(f"Failed to clean up build folder: {e}")


if __name__ == "__main__":
    main()
