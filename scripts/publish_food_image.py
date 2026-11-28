
import io
import json
import re
import time
import html
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
IMAGE_DIR = ROOT / "images"
IMAGE_PATH = IMAGE_DIR / "paste-bolognese.webp"
CREDITS_PATH = IMAGE_DIR / "paste-bolognese.json"

API = "https://commons.wikimedia.org/w/api.php"

MAX_DOWNLOAD = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000

Image.MAX_IMAGE_PIXELS = MAX_PIXELS

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": (
        "MasterchefGica/4.0 "
        "(https://github.com/alexvnastase-netizen/masterchef-gica)"
    )
})

LICENSES = {
    "CC BY 2.0": "by/2.0",
    "CC BY 2.5": "by/2.5",
    "CC BY 3.0": "by/3.0",
    "CC BY 4.0": "by/4.0",
    "CC BY-SA 2.0": "by-sa/2.0",
    "CC BY-SA 2.5": "by-sa/2.5",
    "CC BY-SA 3.0": "by-sa/3.0",
    "CC BY-SA 4.0": "by-sa/4.0",
}

QUERIES = [
    "spaghetti bolognese",
    "pasta bolognese",
    "spaghetti alla bolognese",
    "spaghetti sauce bolognese",
    "espaguetis a la bolonesa"
]


def clean_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return " ".join(value.split())


def metadata_value(metadata, key):
    value = metadata.get(key, {}).get("value", "")
    return clean_text(value)


def safe_url(url, host):
    parsed = urlparse(url or "")
    return (
        parsed.scheme == "https"
        and parsed.hostname == host
        and parsed.username is None
        and parsed.password is None
    )


def get_json(params):
    for attempt in range(3):
        response = SESSION.get(
            API,
            params=params,
            timeout=40
        )

        if response.status_code in (429, 500, 502, 503, 504):
            time.sleep(5 * (attempt + 1))
            continue

        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise RuntimeError("Wikimedia API returned an error")

        return data

    raise RuntimeError("Wikimedia temporarily unavailable")


def search_images(query):
    data = get_json({
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": 25,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1280,
        "maxlag": 5
    })

    return data.get("query", {}).get("pages", [])


def evaluate(page, query):
    title = page.get("title", "")

    infos = page.get("imageinfo", [])

    if not infos:
        return None

    info = infos[0]
    metadata = info.get("extmetadata", {})

    license_name = metadata_value(
        metadata, "LicenseShortName"
    )

    license_url = metadata_value(
        metadata, "LicenseUrl"
    )

    author = metadata_value(metadata, "Artist")

    description = metadata_value(
        metadata, "ImageDescription"
    )

    if license_name not in LICENSES:
        print(f"[REJECT] Unsupported license: {title}")
        return None

    expected_license = (
        "https://creativecommons.org/licenses/"
        + LICENSES[license_name]
        + "/"
    )

    if license_url.replace(
        "http://", "https://", 1
    ).rstrip("/") != expected_license.rstrip("/"):
        print(f"[REJECT] License mismatch: {title}")
        return None

    if not author:
        print(f"[REJECT] Missing author: {title}")
        return None

    if metadata_value(metadata, "Restrictions"):
        print(f"[REJECT] Additional restrictions: {title}")
        return None

    if info.get("mime") not in (
        "image/jpeg",
        "image/png",
        "image/webp"
    ):
        return None

    width = info.get("width", 0)
    height = info.get("height", 0)

    if width < 640 or height < 400:
        print(f"[REJECT] Small image: {title}")
        return None

    download_url = info.get("thumburl") or info.get("url")

    source_url = info.get("descriptionurl", "")

    if not safe_url(
        download_url, "upload.wikimedia.org"
    ):
        return None

    if not safe_url(
        source_url, "commons.wikimedia.org"
    ):
        return None

    if not urlparse(source_url).path.startswith(
        "/wiki/File:"
    ):
        return None

    title_lower = title.casefold()

    combined = (
        title + " " + description
    ).casefold()

    if not re.search(
        r"bolognese|bolognaise|bolonesa|bolognesa",
        combined
    ):
        print(f"[REJECT] Missing dish concept: {title}")
        return None

    if not re.search(
        r"spaghetti|pasta|espaguetis|spaghettis",
        combined
    ):
        return None

    blocked = [
        "logo", "diagram", "illustration",
        "advertisement", "packaging",
        "uncooked", "raw meat"
    ]

    if any(word in title_lower for word in blocked):
        print(f"[REJECT] Irrelevant image: {title}")
        return None

    score = 50

    if "bolognese" in title_lower:
        score += 30

    if "spaghetti" in title_lower:
        score += 20

    if "pasta" in title_lower:
        score += 10

    if width >= 1200:
        score += 10

    if width >= height:
        score += 5

    return {
        "title": title,
        "author": author,
        "license": license_name,
        "license_url": expected_license,
        "source_url": source_url,
        "download_url": download_url,
        "search_query": query,
        "score": score
    }


def find_candidates():
    candidates = {}

    for query in QUERIES:
        print(f"[SEARCH] {query}")

        for page in search_images(query):
            candidate = evaluate(page, query)

            if candidate:
                title = candidate["title"]

                previous = candidates.get(title)

                if (
                    previous is None
                    or candidate["score"] > previous["score"]
                ):
                    candidates[title] = candidate

        time.sleep(1)

    return sorted(
        candidates.values(),
        key=lambda item: item["score"],
        reverse=True
    )


def download_image(url):
    with SESSION.get(
        url,
        stream=True,
        timeout=60,
        allow_redirects=False
    ) as response:

        response.raise_for_status()

        if response.status_code != 200:
            raise ValueError("Unexpected download response")

        content_type = response.headers.get(
            "Content-Type", ""
        )

        if not content_type.startswith("image/"):
            raise ValueError("Response is not an image")

        declared_size = int(
            response.headers.get("Content-Length", "0")
        )

        if declared_size > MAX_DOWNLOAD:
            raise ValueError("Image exceeds download limit")

        content = bytearray()

        for chunk in response.iter_content(65536):
            content.extend(chunk)

            if len(content) > MAX_DOWNLOAD:
                raise ValueError("Download exceeds limit")

    return bytes(content)


def optimize_image(content):
    with Image.open(io.BytesIO(content)) as image:
        image.verify()

    with Image.open(io.BytesIO(content)) as image:

        if image.width * image.height > MAX_PIXELS:
            raise ValueError("Image resolution exceeds limit")

        image = ImageOps.exif_transpose(image)

        image.thumbnail(
            (1200, 900),
            Image.Resampling.LANCZOS
        )

        if image.width < 600 or image.height < 350:
            raise ValueError("Optimized image is too small")

        image = image.convert("RGB")

        output = io.BytesIO()

        image.save(
            output,
            format="WEBP",
            quality=82,
            method=6
        )

        return output.getvalue(), image.size


def publish_test_image():
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    if IMAGE_PATH.exists() or CREDITS_PATH.exists():
        print("[SKIP] Existing image or attribution file")
        print("[OK] Existing files were not overwritten")
        return

    candidates = find_candidates()

    print(f"[INFO] Accepted candidates: {len(candidates)}")

    if not candidates:
        raise SystemExit(
            "[ERROR] No suitable licensed image found"
        )

    for candidate in candidates[:5]:

        print(f"[CANDIDATE] {candidate['title']}")

        try:
            content = download_image(
                candidate["download_url"]
            )

            optimized, dimensions = optimize_image(content)

        except (
            requests.RequestException,
            ValueError,
            OSError
        ) as exc:
            print(f"[REJECT] Download/optimization: {exc}")
            continue

        credits = {
            "dish_name": "Paste bolognese",
            "dish_key": "paste-bolognese",
            "image_path": "images/paste-bolognese.webp",
            "source_type": "wikimedia",
            "source_title": candidate["title"],
            "source_url": candidate["source_url"],
            "author_name": candidate["author"],
            "license_name": candidate["license"],
            "license_url": candidate["license_url"],
            "search_query": candidate["search_query"],
            "changes": "Resized and converted to WebP",
            "width": dimensions[0],
            "height": dimensions[1],
            "file_size_bytes": len(optimized)
        }

        with IMAGE_PATH.open("xb") as file:
            file.write(optimized)

        with CREDITS_PATH.open(
            "x", encoding="utf-8"
        ) as file:
            json.dump(
                credits,
                file,
                ensure_ascii=False,
                indent=2
            )
            file.write("\n")

        print(f"[OK] Image: {IMAGE_PATH.name}")
        print(f"[OK] Dimensions: {dimensions}")
        print(f"[OK] Size: {len(optimized) / 1024:.1f} KB")
        print(f"[OK] Author: {credits['author_name']}")
        print(f"[OK] License: {credits['license_name']}")
        print(f"[OK] Source: {credits['source_url']}")
        print("[SUCCESS] Image and attribution prepared")

        return

    raise SystemExit(
        "[ERROR] No candidate could be downloaded"
    )


if __name__ == "__main__":
    publish_test_image()
