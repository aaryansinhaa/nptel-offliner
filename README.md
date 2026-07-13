NPTEL Offliner (nptel2zim)
==========================

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

`nptel2zim` allows you to scrape public courses from the National Programme on Technology Enhanced Learning ([NPTEL](https://nptel.ac.in/)) and package them offline into [ZIM files](https://openzim.org) for offline reading on Kiwix.

It crawls NPTEL's SvelteKit API client endpoints to download:
*   **Course Outline & Metadata:** Syllabus structure, lecture titles, descriptions, and professor details.
*   **Textbooks & Subtitles:** PDF textbooks and `.vtt` subtitles/transcripts via the robust `gdown` library (credential-free).
*   **Videos:** Direct lecture videos via `yt-dlp`, optionally re-compressing them to lower resolutions to fit size limits.
*   **Viewer UI:** Embeds a responsive offline Vue.js application (`zimui`) compiled as a static website with Vite.

`nptel2zim` adheres to openZIM's [Contribution Guidelines](https://github.com/openzim/overview/wiki/Contributing).

---

# Prerequisites

*   [`ffmpeg`](https://ffmpeg.org/) for video transcoding and compression.
*   [`Node.js` & `npm`](https://nodejs.org/) to install and compile dependencies for the Vue.js viewer UI.
*   [Hatch](https://hatch.pypa.io/) to create and manage the Python virtual environment.

---

# Installation & Setup

`nptel2zim` is a Python 3 tool. The easiest way to run it locally is with Hatch and the included virtual environment.

### 1. Build the Vue.js UI
The offline viewer must be built before packaging a ZIM file:
```sh
cd zimui
npm install
npm run build
cd ..
```

### 2. Activate the Python environment
You can either use Hatch directly or activate the existing virtual environment:
```sh
hatch shell
```

If `hatch shell` is unavailable in your terminal, use:
```sh
source .venv/bin/activate
```

### 3. Verify the CLI
Check that the command is available:
```sh
hatch run nptel2zim -- --help
```

Or, if you activated `.venv` manually:
```sh
python -m scraper.cli --help
```

---

# How to Use

Run the scraper with a full NPTEL course URL or the 9-digit course ID.

### Basic scrape
This downloads the course outline, transcripts, books, and videos, then packages everything into a ZIM file:
```sh
hatch run nptel2zim -- --url "https://nptel.ac.in/courses/106106182" --max-resolution 480
```

You can also pass just the course ID:
```sh
hatch run nptel2zim -- --url 106106182
```

### Skip videos
Use this for a faster run that only downloads the course outline and text assets:
```sh
hatch run nptel2zim -- --url 106106182 --skip-video
```

### Limit the scrape
This is useful for testing because it only processes the first week:
```sh
hatch run nptel2zim -- --url 106106182 --skip-video --limit-weeks 1
```

### Choose the output file
Save the final ZIM somewhere specific:
```sh
hatch run nptel2zim -- --url 106106182 --output output/my_course.zim
```

### Common run notes
- The command requires the `zimui/dist` build output.
- `ffmpeg` is needed for video transcoding.
- If you prefer, `python -m scraper.cli` works the same way inside the activated `.venv`.

---

# Docker

You can build and run the app entirely in Docker.

### Build the image
```sh
docker build -t nptel-offliner .
```

### Smoke test the container
Verify that the CLI starts correctly:
```sh
docker run --rm nptel-offliner --help
```

### Run a scrape from Docker
Mount the local `output/` directory so the generated `.zim` file is saved on your host:
```sh
docker run --rm \
	-v "$PWD/output:/app/output" \
	nptel-offliner \
	--url 106106182 \
```


---

# CLI Arguments Reference

| CLI Option | Description |
| :--- | :--- |
| `--url` | **Required.** NPTEL Course URL or 9-digit technical course ID (e.g. `106106182`). |
| `--skip-video` | Skip downloading YouTube lecture videos. |
| `--max-resolution` | Maximum height of downloaded videos (default: `480`). |
| `--limit-weeks` | Limit scraping to the first `N` weeks of the course. |
| `--optimization-cache` | S3 URL (with credentials & bucket) to read/write cached transcoded videos. |
| `--use-any-optimized-version` | Download any available video resolution from the S3 cache if exact resolution matches fail. |
| `--main-color` | Override UI primary branding color (CSS hex or string, e.g. `#4385f5`). |
| `--secondary-color` | Override UI secondary branding color (CSS hex or string). |
| `--profile` | Path to a local square PNG file (e.g., 48x48 or 96x96) to use as the Kiwix library catalog illustration. |
| `--institute-logo` | Path to a local PNG file to use as the coordinating institute logo (bypasses CDN `403` request blocks). |
| `--output` | Custom destination path for the compiled `.zim` file. |

---

# Development & Testing

Ensure all modifications are covered by unit tests. You can execute the test suite via Hatch:

```sh
hatch run test
```

Or manually inside your active virtual environment shell:
```sh
PYTHONPATH=. pytest
```

---

# License

[GPLv3](https://www.gnu.org/licenses/gpl-3.0) or later. See [LICENSE](LICENSE) for more details.