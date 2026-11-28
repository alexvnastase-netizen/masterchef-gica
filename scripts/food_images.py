
import os
import re
import io
import json
import time
import argparse
import unicodedata
from pathlib import Path
from html import unescape
from urllib.parse import urlparse

import requests
from PIL import Image, ImageOps


# MASTERCHEF GICA V4 - AUTO IMAGES

ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIR = ROOT / "images"
MANIFEST = ROOT / "images" / "commons-manifest.json"

COMMONS_API = "https://commons.wikimedia.org/w/api.php"

MAX_DOWNLOAD = 15 * 1024 * 1024
MAX_IMAGES = 20

Image.MAX_IMAGE_PIXELS = 25000000

USER_AGENT = (
    "MasterchefGicaFoodImages/1.0 "
    "(https://github.com/alexvnastase-netizen/masterchef-gica)"
)

LICENSES = {
    "CC BY 4.0":
        "https://creativecommons.org/licenses/by/4.0/",
    "CC BY 3.0":
        "https://creativecommons.org/licenses/by/3.0/",
    "CC BY 2.0":
        "https://creativecommons.org/licenses/by/2.0/",
    "CC0":
        "https://creativecommons.org/publicdomain/zero/1.0/",
}

SEARCH_TERMS = {
    "pui-teriyaki": "teriyaki chicken",
    "noodles-cu-pui-si-legume":
        "chicken vegetable noodles",
    "orez-prajit-cu-pui-si-legume":
        "chicken fried rice",
    "pui-la-gratar-cu-orez":
        "grilled chicken rice",
    "ostropel-de-porc":
        "pork tomato garlic stew",
    "tocanita-de-porc-cu-orez":
        "pork stew rice",
    "mazare-cu-carne-de-porc":
        "pork green peas stew",
    "cotlet-cu-cartofi-la-ninja":
        "pork chop potatoes",
    "cotlet-cu-legume-in-sos-de-soia":
        "pork vegetables soy sauce",
    "fasii-de-porc-cu-noodles":
        "pork noodles",
    "chiftelute-cu-sos-si-orez":
        "meatballs sauce rice",
    "paste-bolognese":
        "spaghetti bolognese",
    "musaca-de-cartofi":
        "potato moussaka",
    "quesadilla-cu-pui":
        "chicken quesadilla",
    "crispy-de-pui-cu-cartofi":
        "fried chicken french fries",
    "wrap-cu-pui-la-gratar":
        "grilled chicken wrap",
    "tocanita-de-cartofi-cu-porc":
        "pork potato stew",
    "cotlet-de-porc-la-gratar":
        "grilled pork chop",
    "chiftelute-marinate":
        "meatballs tomato sauce",
    "shaorma-de-casa-cu-pui":
        "chicken shawarma",
}

STOP_WORDS = {
    "with", "and", "the", "food",
    "dish", "meal", "of", "cu",
    "si", "de", "la", "in",
}

EXCLUDED_WORDS = {
    "logo", "icon", "diagram",
    "map", "drawing", "illustration",
    "packaging", "menu cover",
    "raw meat", "uncooked",
}

session = requests.Session()

session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
})


def slugify(value):

    value = unicodedata.normalize(
        "NFKD", str(value)
    )

    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    value = value.lower()

    return re.sub(
        r"[^a-z0-9]+", "-", value
    ).strip("-")


def clean_text(value):

    value = unescape(str(value or ""))

    value = re.sub(
        r"<[^>]+>", " ", value
    )

    return " ".join(value.split())


def tokens(value):

    return {
        word for word in slugify(value).split("-")
        if word and word not in STOP_WORDS
    }


def safe_url(value, allowed_host):

    try:
        parsed = urlparse(value)

        return (
            parsed.scheme == "https"
            and parsed.hostname == allowed_host
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
        )

    except (ValueError, TypeError):
        return False


def api_get(params):

    for attempt in range(3):

        try:
            response = session.get(
                COMMONS_API,
                params=params,
                timeout=30,
                allow_redirects=False,
            )

            if response.status_code in (
                429, 500, 502, 503, 504
            ):

                if attempt == 2:
                    response.raise_for_status()

                time.sleep(5 * (attempt + 1))
                continue

            if response.status_code != 200:
                raise RuntimeError(
                    "Wikimedia HTTP "
                    + str(response.status_code)
                )

            data = response.json()

            if "error" in data:
                raise RuntimeError(
                    "Wikimedia API error"
                )

            return data

        except (
            requests.Timeout,
            requests.ConnectionError,
        ):

            if attempt == 2:
                raise

            time.sleep(5 * (attempt + 1))

    raise RuntimeError("Wikimedia indisponibil")


def metadata_value(metadata, key):

    return clean_text(
        metadata.get(key, {}).get("value", "")
    )


def search_commons(query):

    data = api_get({
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "generator": "search",
        "gsrsearch": query + " filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": 20,
        "prop": "imageinfo",
        "iiprop": (
            "url|size|mime|extmetadata"
        ),
        "iiurlwidth": 1000,
        "iiextmetadatalanguage": "en",
        "maxlag": 5,
    })

    return data.get(
        "query", {}
    ).get("pages", [])


def evaluate_candidate(page, query):

    infos = page.get("imageinfo", [])

    if not infos:
        return None

    info = infos[0]

    metadata = info.get(
        "extmetadata", {}
    )

    license_name = metadata_value(
        metadata, "LicenseShortName"
    )

    if license_name not in LICENSES:
        return None

    license_url = metadata_value(
        metadata, "LicenseUrl"
    )

    if (
        license_url.rstrip("/")
        != LICENSES[license_name].rstrip("/")
    ):
        return None

    restrictions = metadata_value(
        metadata, "Restrictions"
    )

    if restrictions:
        return None

    author = metadata_value(
        metadata, "Artist"
    )

    if not author:
        return None

    credit = metadata_value(
        metadata, "Credit"
    )

    attribution = metadata_value(
        metadata, "Attribution"
    )

    mime = info.get("mime", "")

    if mime not in {
        "image/jpeg",
        "image/png",
        "image/webp",
    }:
        return None

    width = info.get("width", 0)
    height = info.get("height", 0)

    if width < 600 or height < 400:
        return None

    if not 0.65 <= width / height <= 2.8:
        return None

    title = page.get("title", "")

    description = metadata_value(
        metadata, "ImageDescription"
    )

    categories = metadata_value(
        metadata, "Categories"
    )

    searchable = (
        title + " " + description
        + " " + categories
    ).lower()

    if any(
        word in searchable
        for word in EXCLUDED_WORDS
    ):
        return None

    required = tokens(query)

    if not required:
        return None

    found = tokens(
        title + " " + description
    )

    matched = required & found

    relevance = (
        len(matched) / len(required)
    )

    # Toate cuvintele importante trebuie
    # sa apara in titlu sau descriere.

    if relevance < 1.0:
        return None

    title_matches = len(
        required & tokens(title)
    )

    score = (
        relevance * 100
        + title_matches * 10
        + min(width, 2000) / 100
    )

    download_url = (
        info.get("thumburl")
        or info.get("url")
    )

    source_url = info.get(
        "descriptionurl", ""
    )

    if not safe_url(
        download_url,
        "upload.wikimedia.org"
    ):
        return None

    if not safe_url(
        source_url,
        "commons.wikimedia.org"
    ):
        return None

    return {
        "title": title,
        "score": score,
        "download_url": download_url,
        "source_url": source_url,
        "author_name": author,
        "license_name": license_name,
        "license_url": LICENSES[license_name],
        "credit": credit,
        "attribution": attribution,
    }


def find_best_image(query):

    candidates = []

    for page in search_commons(query):

        candidate = evaluate_candidate(
            page, query
        )

        if candidate:
            candidates.append(candidate)

    candidates.sort(
        key=lambda x: x["score"],
        reverse=True,
    )

    return candidates


def download_image(url):

    if not safe_url(
        url, "upload.wikimedia.org"
    ):
        raise ValueError("Adresa nepermisa")

    with session.get(
        url,
        stream=True,
        timeout=(15, 45),
        allow_redirects=False,
        headers={"Accept": "image/*"},
    ) as response:

        if response.status_code != 200:
            raise RuntimeError(
                "Descarcare HTTP "
                + str(response.status_code)
            )

        content_type = response.headers.get(
            "Content-Type", ""
        ).split(";")[0].lower()

        if content_type not in {
            "image/jpeg",
            "image/png",
            "image/webp",
        }:
            raise ValueError(
                "Format de imagine nepermis"
            )

        buffer = io.BytesIO()
        total = 0

        for chunk in response.iter_content(
            chunk_size=65536
        ):

            total += len(chunk)

            if total > MAX_DOWNLOAD:
                raise ValueError(
                    "Imagine prea mare"
                )

            buffer.write(chunk)

    buffer.seek(0)

    return buffer


def optimize_image(buffer, destination):

    with Image.open(buffer) as original:

        if original.format not in {
            "JPEG", "PNG", "WEBP"
        }:
            raise ValueError(
                "Fisierul nu este o imagine acceptata"
            )

        if (
            original.width * original.height
            > Image.MAX_IMAGE_PIXELS
        ):
            raise ValueError(
                "Rezolutie prea mare"
            )

        if (
            original.width < 600
            or original.height < 400
        ):
            raise ValueError(
                "Rezolutie insuficienta"
            )

        original.load()

        image = ImageOps.exif_transpose(
            original
        ).convert("RGB")

        image.thumbnail(
            (800, 600),
            Image.Resampling.LANCZOS,
        )

        output = io.BytesIO()

        for quality in (82, 76, 70, 64):

            output.seek(0)
            output.truncate(0)

            image.save(
                output,
                format="WEBP",
                quality=quality,
                method=6,
            )

            if output.tell() <= 180 * 1024:
                break

        if output.tell() > 250 * 1024:
            raise ValueError(
                "Imaginea optimizata este prea mare"
            )

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        # Nu suprascriem fotografiile existente.

        with destination.open("xb") as file:
            file.write(output.getvalue())

    return destination.stat().st_size


def load_manifest():

    if not MANIFEST.exists():
        return {}

    return json.loads(
        MANIFEST.read_text(
            encoding="utf-8"
        )
    )


def save_manifest(manifest):

    MANIFEST.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary = MANIFEST.with_suffix(
        ".json.tmp"
    )

    temporary.write_text(
        json.dumps(
            manifest,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )

    temporary.replace(MANIFEST)


def process_dish(
    dish_name,
    search_query=None,
    dry_run=False,
):

    key = slugify(dish_name)

    if not key:
        return "invalid"

    destination = IMAGE_DIR / (
        key + ".webp"
    )

    manifest = load_manifest()

    if destination.exists():

        print(
            "[EXISTA]",
            dish_name
        )

        return "existing"

    query = (
        search_query
        or SEARCH_TERMS.get(key)
    )

    if not query:

        print(
            "[FARA TERMEN DE CAUTARE]",
            dish_name
        )

        return "no_query"

    print(
        "[CAUTARE]",
        dish_name,
        "->",
        query
    )

    candidates = find_best_image(query)

    if not candidates:

        print(
            "[NICIO IMAGINE POTRIVITA]",
            dish_name
        )

        return "not_found"

    if dry_run:

        for candidate in candidates[:3]:

            print(
                "[CANDIDAT]",
                candidate["title"],
                candidate["license_name"],
                candidate["source_url"],
            )

        return "candidate_found"

    for candidate in candidates[:3]:

        try:

            buffer = download_image(
                candidate["download_url"]
            )

            # Salvam atribuirea inaintea imaginii.
            # Manifestul va fi public in GitHub.

            record = {
                "dish_key": key,
                "dish_name": dish_name,
                "image_path":
                    "images/" + key + ".webp",
                "alt_text": dish_name,
                "source_type": "wikimedia",
                "source_url":
                    candidate["source_url"],
                "author_name":
                    candidate["author_name"],
                "license_name":
                    candidate["license_name"],
                "license_url":
                    candidate["license_url"],
                "original_title":
                    candidate["title"],
                "credit":
                    candidate["credit"],
                "attribution":
                    candidate["attribution"],
                "search_query": query,
                "modifications":
                    "Resized and converted to WebP",
            }

            manifest[key] = record

            save_manifest(manifest)

            size = optimize_image(
                buffer,
                destination,
            )

            print(
                "[SALVAT]",
                destination.name,
                round(size / 1024),
                "KB",
            )

            return "downloaded"

        except Exception as error:

            print(
                "[CANDIDAT RESPINS]",
                type(error).__name__,
                str(error),
            )

            if destination.exists():
                raise

            manifest.pop(key, None)
            save_manifest(manifest)

    return "download_failed"


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dish",
        help="Denumirea preparatului",
    )

    parser.add_argument(
        "--query",
        help="Termen de cautare in engleza",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
    )

    parser.add_argument(
        "--jobs",
        help="Fisier JSON cu preparate",
    )

    args = parser.parse_args()

    if args.dish:

        jobs = [{
            "dish_name": args.dish,
            "search_query": args.query,
        }]

    elif args.jobs:

        jobs = json.loads(
            Path(args.jobs).read_text(
                encoding="utf-8"
            )
        )

    else:

        parser.error(
            "Foloseste --dish sau --jobs"
        )

    results = {}

    for job in jobs[:MAX_IMAGES]:

        name = job["dish_name"]

        try:

            result = process_dish(
                name,
                job.get("search_query"),
                args.dry_run,
            )

        except Exception as error:

            result = "error"

            print(
                "[EROARE]",
                name,
                type(error).__name__,
                str(error),
            )

        results[name] = result

        time.sleep(2)

    print(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
