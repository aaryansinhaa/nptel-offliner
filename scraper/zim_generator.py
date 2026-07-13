import logging
import mimetypes
import os
from datetime import datetime

import libzim
import libzim.writer

logger = logging.getLogger("nptel2zim.zim_generator")

# Register VTT and other custom mimetypes if not present
mimetypes.add_type("text/vtt", ".vtt")
mimetypes.add_type("application/json", ".json")


def optimize_png(file_path):
    """
    Losslessly optimizes a PNG file using Pillow to reduce size.
    """
    try:
        from PIL import Image

        if not os.path.exists(file_path):
            return
        initial_size = os.path.getsize(file_path)
        with Image.open(file_path) as img:
            img.save(file_path, optimize=True, format="PNG")
        final_size = os.path.getsize(file_path)
        logger.info(
            f"Optimized PNG {os.path.basename(file_path)}: {initial_size} -> {final_size} bytes"
        )
    except Exception as e:
        logger.warning(f"Failed to optimize PNG {file_path}: {e}")


class ZimFileItem(libzim.BaseWritingItem):
    """
    Represents an item in the ZIM archive backed by a local file.
    """

    def __init__(self, zim_path, title, mimetype, local_filepath):
        super().__init__()
        self.zim_path = zim_path
        self.title = title
        self.mimetype = mimetype
        self.local_filepath = local_filepath

    def get_path(self):
        return self.zim_path

    def get_title(self):
        return self.title

    def get_mimetype(self):
        return self.mimetype

    def get_contentprovider(self):
        return libzim.writer.FileProvider(self.local_filepath)

    def get_hints(self):
        # Do not compress already compressed binary file formats (videos, audio, images, pdfs)
        # to optimize ZIM generation speed and size.
        should_compress = True
        ext = os.path.splitext(self.local_filepath)[1].lower()
        if ext in [
            ".mp4",
            ".webm",
            ".ts",
            ".mp3",
            ".ogg",
            ".wav",
            ".png",
            ".jpg",
            ".jpeg",
            ".gif",
            ".webp",
            ".pdf",
        ]:
            should_compress = False

        hints = {libzim.writer.Hint.COMPRESS: should_compress}
        if self.zim_path == "C/index.html":
            hints[libzim.writer.Hint.FRONT_ARTICLE] = True
        return hints


class ZimGenerator:
    def create_zim(
        self,
        src_dir,
        output_zim_path,
        title,
        description,
        creator_name,
        language="eng",
        publisher="openZIM",
        profile_path=None,
    ):
        """
        Creates a ZIM file from a local directory recursively using python-libzim.
        """
        logger.info(f"Starting ZIM compilation: {output_zim_path}")

        # Ensure output directory exists
        os.makedirs(os.path.dirname(os.path.abspath(output_zim_path)), exist_ok=True)

        # Instantiate ZIM creator
        with libzim.writer.Creator(output_zim_path) as creator:
            # Set main entry path. We put everything in the standard "C" namespace.
            creator.set_mainpath("C/index.html")

            # Configure metadata
            creator.add_metadata("Title", title)
            creator.add_metadata("Description", description)
            creator.add_metadata("Creator", creator_name)
            creator.add_metadata("Language", language)
            creator.add_metadata("Publisher", publisher)
            creator.add_metadata("Date", datetime.now().strftime("%Y-%m-%d"))

            # Add custom profile illustration if provided
            if profile_path and os.path.exists(profile_path):
                try:
                    logger.info(
                        f"Adding catalog profile illustrations from: {profile_path}"
                    )
                    optimize_png(profile_path)
                    with open(profile_path, "rb") as f:
                        img_bytes = f.read()
                    # 48 and 96 are standard openZIM catalog sizes
                    creator.add_illustration(48, img_bytes)
                    creator.add_illustration(96, img_bytes)
                except Exception as e:
                    logger.warning(f"Failed to add catalog illustrations: {e}")

            # Recursively walk source directory and add items
            file_count = 0
            for root, _, files in os.walk(src_dir):
                for file in files:
                    local_filepath = os.path.join(root, file)
                    if file.lower().endswith(".png"):
                        optimize_png(local_filepath)
                    rel_path = os.path.relpath(local_filepath, src_dir)

                    # Convert backslashes to forward slashes for Windows paths
                    zim_path = "C/" + rel_path.replace("\\", "/")

                    # Guess mimetype
                    mimetype, _ = mimetypes.guess_type(local_filepath)
                    if not mimetype:
                        mimetype = "application/octet-stream"

                    # Simple title for items
                    item_title = file
                    if file == "index.html":
                        item_title = title

                    item = ZimFileItem(
                        zim_path=zim_path,
                        title=item_title,
                        mimetype=mimetype,
                        local_filepath=local_filepath,
                    )

                    creator.add_item(item)
                    file_count += 1

            logger.info(f"Successfully compiled ZIM archive with {file_count} files.")

        return output_zim_path
