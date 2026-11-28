
import re
import io
import json
import time
import argparse
import unicodedata

from pathlib import Path
from html import unescape
from urllib.parse import urlparse
from collections import Counter
from datetime import datetime, timezone

import requests
from PIL import Image, ImageOps


# ==================================================
# MASTERCHEF GICA V4 - AUTO IMAGES ENGINE V2
# ==================================================

ROOT = Path(__file__).resolve().parents[1]
IMAGE_DIR = ROOT / "images"
MANIFEST = IMAGE_DIR / "commons-manifest.json"

COMMONS_API = "https://commons.wikimedia.org/w/api.php"

MAX_DOWNLOAD = 15 * 1024 * 1024
MAX_IMAGES = 20
MAX_QUERIES = 6
MAX_CANDIDATES = 5

Image.MAX_IMAGE_PIXELS = 25000000

USER_AGENT = (
    "MasterchefGicaFoodImages/2.0 "
    "(https://github.com/alexvnastase-netizen/masterchef-gica)"
)

# ==================================================
# LICENTE ACCEPTATE
# ==================================================

LICENSES = {
    "CC BY 4.0":
        "https://creativecommons.org/licenses/by/4.0/",
    "CC BY 3.0":
        "https://creativecommons.org/licenses/by/3.0/",
    "CC BY 2.5":
        "https://creativecommons.org/licenses/by/2.5/",
    "CC BY 2.0":
        "https://creativecommons.org/licenses/by/2.0/",
    "CC BY 1.0":
        "https://creativecommons.org/licenses/by/1.0/",
    "CC BY-SA 4.0":
        "https://creativecommons.org/licenses/by-sa/4.0/",
    "CC BY-SA 3.0":
        "https://creativecommons.org/licenses/by-sa/3.0/",
    "CC BY-SA 2.5":
        "https://creativecommons.org/licenses/by-sa/2.5/",
    "CC BY-SA 2.0":
        "https://creativecommons.org/licenses/by-sa/2.0/",
    "CC BY-SA 1.0":
        "https://creativecommons.org/licenses/by-sa/1.0/",
    "CC0":
        "https://creativecommons.org/publicdomain/zero/1.0/",
}


# ==================================================
# DICTIONAR CULINAR MULTILINGV
# ==================================================

SEARCH_TERMS = {
    "pui-teriyaki": [
        "teriyaki chicken",
        "chicken teriyaki rice",
        "pollo teriyaki",
        "poulet teriyaki",
    ],

    "noodles-cu-pui-si-legume": [
        "chicken vegetable noodles",
        "chicken stir fry noodles",
        "chicken noodles vegetables",
        "nouilles poulet legumes",
        "fideos con pollo y verduras",
    ],

    "orez-prajit-cu-pui-si-legume": [
        "chicken fried rice vegetables",
        "chicken fried rice",
        "fried rice with chicken",
        "arroz frito con pollo",
        "riz saute au poulet",
        "nasi goreng ayam",
    ],

    "pui-la-gratar-cu-orez": [
        "grilled chicken rice",
        "grilled chicken with rice",
        "pollo a la plancha con arroz",
        "poulet grille riz",
    ],

    "ostropel-de-porc": [
        "ostropel de porc",
        "pork tomato garlic stew",
        "pork stew tomato garlic",
        "cerdo guisado tomate ajo",
    ],

    "tocanita-de-porc-cu-orez": [
        "pork stew rice",
        "pork stew with rice",
        "cerdo guisado con arroz",
        "ragout de porc riz",
    ],

    "mazare-cu-carne-de-porc": [
        "pork green peas stew",
        "pork and peas stew",
        "cerdo con guisantes",
        "porc petits pois",
    ],

    "cotlet-cu-cartofi-la-ninja": [
        "pork chop potatoes",
        "pork chops roasted potatoes",
        "pork cutlet potatoes",
        "cotelette de porc pommes de terre",
    ],

    "cotlet-cu-legume-in-sos-de-soia": [
        "pork chop vegetables soy sauce",
        "pork vegetables soy sauce",
        "pork stir fry vegetables soy sauce",
    ],

    "fasii-de-porc-cu-noodles": [
        "pork noodles",
        "pork stir fry noodles",
        "noodles with pork",
        "nouilles au porc",
    ],

    "chiftelute-cu-sos-si-orez": [
        "meatballs sauce rice",
        "meatballs with rice sauce",
        "albondigas con arroz salsa",
        "boulettes viande riz sauce",
    ],

    "paste-bolognese": [
        "spaghetti bolognese",
        "pasta bolognese",
        "spaghetti alla bolognese",
        "spaghetti sauce bolognaise",
        "espaguetis a la bolonesa",
    ],

    "musaca-de-cartofi": [
        "potato moussaka",
        "moussaka potatoes",
        "potato meat moussaka",
        "musaca de cartofi",
    ],

    "quesadilla-cu-pui": [
        "chicken quesadilla",
        "chicken quesadillas",
        "quesadilla with chicken",
        "quesadillas de pollo",
        "quesadilla de pollo",
        "quesadilla au poulet",
    ],

    "crispy-de-pui-cu-cartofi": [
        "fried chicken french fries",
        "crispy chicken fries",
        "chicken tenders fries",
        "pollo frito patatas fritas",
    ],

    "wrap-cu-pui-la-gratar": [
        "grilled chicken wrap",
        "grilled chicken tortilla wrap",
        "wrap de pollo a la plancha",
        "wrap poulet grille",
    ],

    "tocanita-de-cartofi-cu-porc": [
        "pork potato stew",
        "pork stew potatoes",
        "cerdo guisado con patatas",
        "ragout porc pommes de terre",
    ],

    "cotlet-de-porc-la-gratar": [
        "grilled pork chop",
        "grilled pork chops",
        "chuleta de cerdo a la parrilla",
        "cotelette de porc grillee",
    ],

    "chiftelute-marinate": [
        "meatballs tomato sauce",
        "meatballs in tomato sauce",
        "albondigas en salsa de tomate",
        "boulettes sauce tomate",
    ],

    "shaorma-de-casa-cu-pui": [
        "chicken shawarma",
        "chicken shawarma wrap",
        "shawarma de pollo",
        "shawarma poulet",
    ],

    "somon-la-cuptor": [
        "baked salmon",
        "oven roasted salmon",
        "salmon al horno",
        "saumon au four",
    ],

    "ostropel-de-pui": [
        "ostropel de pui",
        "chicken tomato garlic stew",
        "chicken stew tomato garlic",
        "pollo guisado tomate ajo",
    ],

    "pizza": [
        "pizza",
        "Italian pizza",
    ],

    "snitel-de-pui": [
        "chicken schnitzel",
        "breaded chicken cutlet",
        "escalope de poulet panee",
    ],
}


# ==================================================
# GRUPURI DE SINONIME
# ==================================================

SYNONYMS = {
    "chicken": {
        "chicken", "pollo", "poulet",
        "pui", "ayam", "huhn",
    },

    "pork": {
        "pork", "porc", "cerdo",
        "schwein", "svinekjott",
    },

    "rice": {
        "rice", "arroz", "riz",
        "orez", "nasi", "reis",
    },

    "noodles": {
        "noodle", "noodles", "nouilles",
        "fideos", "nudeln",
    },

    "vegetables": {
        "vegetable", "vegetables",
        "legumes", "verduras",
        "gemuse", "legume",
    },

    "potatoes": {
        "potato", "potatoes", "patata",
        "patatas", "cartofi", "kartoffeln",
    },

    "meatballs": {
        "meatball", "meatballs",
        "albondigas", "boulettes",
        "chiftelute",
    },

    "quesadilla": {
        "quesadilla", "quesadillas",
    },

    "bolognese": {
        "bolognese", "bolognaise",
        "bolonesa", "bolognesa",
    },

    "grilled": {
        "grill", "grilled", "grille",
        "gratar", "parrilla", "plancha",
        "gegrillt",
    },

    "fried": {
        "fried", "frito", "frita",
        "frit", "prajit", "saute",
        "goreng",
    },

    "baked": {
        "baked", "roasted", "oven",
        "horno", "four", "cuptor",
    },

    "stew": {
        "stew", "ragout", "guisado",
        "guisada", "tocanita",
    },

    "tomato": {
        "tomato", "tomatoes", "tomate",
        "tomates", "rosii",
    },

    "garlic": {
        "garlic", "ajo", "ail",
        "usturoi",
    },

    "sauce": {
        "sauce", "salsa", "sos",
    },

    "salmon": {
        "salmon", "saumon", "somon",
    },

    "shawarma": {
        "shawarma", "shaorma", "shwarma",
    },

    "peas": {
        "peas", "guisantes", "pois",
        "mazare",
    },

    "wrap": {
        "wrap", "wraps",
    },

    "chop": {
        "chop", "chops", "cotlet",
        "chuleta", "cotelette",
    },

    "pasta": {
        "pasta", "paste", "spaghetti",
        "espaguetis", "spaghete",
    },
}


STOP_WORDS = {
    "with", "and", "the", "food",
    "dish", "meal", "of", "cu",
    "si", "de", "la", "in", "con",
    "avec", "au", "a", "en", "alla",
    "el", "al", "y", "et", "der",
    "die", "das", "und", "file",
    "jpg", "jpeg", "png", "webp",
    "ninja", "casa", "homemade",
}


EXCLUDED_WORDS = {
    "logo", "icon", "diagram",
    "drawing", "illustration",
    "packaging", "uncooked",
    "raw meat", "menu cover",
    "advertisement", "poster",
    "restaurant interior",
    "restaurant exterior",
}


session = requests.Session()

session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "application/json",
})


# ==================================================
# FUNCTII GENERALE
# ==================================================

def slugify(value):

    value = unicodedata.normalize(
        "NFKD", str(value)
    )

    value = "".join(
        c for c in value
        if not unicodedata.combining(c)
    )

    return re.sub(
        r"[^a-z0-9]+",
        "-",
        value.lower(),
    ).strip("-")


def clean_text(value):

    value = unescape(str(value or ""))

    value = re.sub(
        r"<[^>]+>", " ", value
    )

    return " ".join(value.split())


def tokens(value):

    return {
        word
        for word in slugify(value).split("-")
        if word and word not in STOP_WORDS
    }


def concepts(value):

    result = set()

    for word in tokens(value):

        matched = False

        for concept, synonyms in SYNONYMS.items():

            if word in synonyms:

                result.add(concept)
                matched = True
                break

        if not matched:
            result.add(word)

    return result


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


def metadata_value(metadata, key):

    return clean_text(
        metadata.get(key, {}).get("value", "")
    )


def normalize_license(value):

    value = value.strip().upper()

    if value in {
        "CC0 1.0",
        "CC0 1.0 UNIVERSAL",
    }:
        return "CC0"

    return value


def normalize_license_url(value):

    value = value.strip()

    if value.startswith("http://"):
        value = "https://" + value[7:]

    return value.rstrip("/")


# ==================================================
# WIKIMEDIA API
# ==================================================

def api_get(params):

    params = dict(params)

    params.update({
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "maxlag": 5,
    })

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

                error = data["error"]

                if (
                    error.get("code") == "maxlag"
                    and attempt < 2
                ):
                    time.sleep(10)
                    continue

                raise RuntimeError(
                    "Wikimedia API: "
                    + str(error.get("code"))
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


def image_parameters():

    return {
        "prop": "imageinfo|categories",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 1000,
        "iiextmetadatalanguage": "en",
        "cllimit": 30,
    }


def search_commons(query):

    params = image_parameters()

    params.update({
        "generator": "search",
        "gsrsearch": query + " filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": 20,
    })

    data = api_get(params)

    return data.get(
        "query", {}
    ).get("pages", [])


def search_categories(query):

    data = api_get({
        "list": "search",
        "srsearch": query,
        "srnamespace": 14,
        "srlimit": 3,
    })

    categories = data.get(
        "query", {}
    ).get("search", [])

    pages = []

    for category in categories:

        title = category.get("title")

        if not title:
            continue

        print("[CATEGORIE]", title)

        params = image_parameters()

        params.update({
            "generator": "categorymembers",
            "gcmtitle": title,
            "gcmtype": "file",
            "gcmlimit": 15,
        })

        result = api_get(params)

        pages.extend(
            result.get(
                "query", {}
            ).get("pages", [])
        )

        time.sleep(1)

    return pages


# ==================================================
# EVALUAREA RELEVANTEI
# ==================================================

def evaluate_candidate(
    page,
    query,
    required_concepts,
    rejected,
):

    infos = page.get("imageinfo", [])

    if not infos:

        rejected["no_imageinfo"] += 1
        return None

    info = infos[0]
    metadata = info.get("extmetadata", {})

    license_name = normalize_license(
        metadata_value(
            metadata,
            "LicenseShortName",
        )
    )

    if license_name not in LICENSES:

        rejected[
            "license_not_allowed:"
            + (license_name or "unknown")
        ] += 1

        return None

    license_url = metadata_value(
        metadata,
        "LicenseUrl",
    )

    if (
        normalize_license_url(license_url)
        != normalize_license_url(
            LICENSES[license_name]
        )
    ):

        rejected["license_url_mismatch"] += 1
        return None

    restrictions = metadata_value(
        metadata,
        "Restrictions",
    )

    if restrictions:

        rejected["restrictions"] += 1
        return None

    author = metadata_value(
        metadata,
        "Artist",
    )

    if not author:

        rejected["missing_author"] += 1
        return None

    mime = info.get("mime", "")

    if mime not in {
        "image/jpeg",
        "image/png",
        "image/webp",
    }:

        rejected["unsupported_format"] += 1
        return None

    width = info.get("width", 0)
    height = info.get("height", 0)

    if width < 600 or height < 400:

        rejected["small_image"] += 1
        return None

    if not 0.65 <= width / height <= 2.8:

        rejected["bad_aspect_ratio"] += 1
        return None

    title = page.get("title", "")

    description = metadata_value(
        metadata,
        "ImageDescription",
    )

    categories = " ".join(
        item.get("title", "")
        for item in page.get("categories", [])
    )

    searchable = (
        title + " " + description
        + " " + categories
    ).lower()

    if any(
        word in searchable
        for word in EXCLUDED_WORDS
    ):

        rejected["excluded_content"] += 1
        return None

    required = set(required_concepts)

    if not required:

        rejected["empty_query"] += 1
        return None

    title_concepts = concepts(title)

    description_concepts = concepts(
        title + " " + description
    )

    all_concepts = concepts(searchable)

    matched = required & all_concepts

    relevance = (
        len(matched) / len(required)
    )

    # Ingredientele principale si metoda
    # de gatire trebuie confirmate textual.

    essential = required & {
        "chicken", "pork", "salmon",
        "rice", "noodles", "potatoes",
        "quesadilla", "bolognese",
        "meatballs", "shawarma", "wrap",
        "grilled", "fried", "baked",
        "stew", "tomato", "garlic",
        "peas", "vegetables", "sauce",
        "chop",
    }

    if not essential.issubset(all_concepts):

        rejected["missing_essential_concepts"] += 1
        return None

    if relevance < 0.75:

        rejected["low_relevance"] += 1
        return None

    if len(required & description_concepts) < 1:

        rejected["weak_title_description"] += 1
        return None

    score = (
        relevance * 100
        + len(required & title_concepts) * 15
        + len(
            required & description_concepts
        ) * 5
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
        "upload.wikimedia.org",
    ):

        rejected["unsafe_download_url"] += 1
        return None

    if not safe_url(
        source_url,
        "commons.wikimedia.org",
    ):

        rejected["unsafe_source_url"] += 1
        return None

    return {
        "title": title,
        "score": score,
        "relevance": round(relevance, 2),
        "download_url": download_url,
        "source_url": source_url,
        "author_name": author,
        "license_name": license_name,
        "license_url": LICENSES[license_name],
        "credit": metadata_value(
            metadata, "Credit"
        ),
        "attribution": metadata_value(
            metadata, "Attribution"
        ),
        "search_query": query,
    }


# ==================================================
# CONSTRUIREA CAUTARILOR
# ==================================================

def build_queries(dish_name, search_query=None):

    key = slugify(dish_name)

    queries = []

    if search_query:

        if isinstance(search_query, list):

            queries.extend(search_query)

        else:

            queries.append(str(search_query))

    queries.extend(
        SEARCH_TERMS.get(key, [])
    )

    if not queries:

        queries.append(dish_name)

    result = []

    for query in queries:

        query = str(query).strip()

        if query and query not in result:

            result.append(query)

    return result[:MAX_QUERIES]


def find_best_images(queries):

    candidates = {}
    rejected = Counter()

    total_pages = 0

    # Prima cautare defineste preparatul.
    # Cautarile alternative nu trebuie sa
    # elimine ingredientele principale.

    required_concepts = concepts(queries[0])

    for query in queries:

        print("[CAUTARE]", query)

        pages = search_commons(query)

        total_pages += len(pages)

        print(
            "[REZULTATE BRUTE]",
            len(pages),
        )

        for page in pages:

            candidate = evaluate_candidate(
                page,
                query,
                required_concepts,
                rejected,
            )

            if not candidate:
                continue

            key = candidate["source_url"]

            previous = candidates.get(key)

            if (
                not previous
                or candidate["score"]
                > previous["score"]
            ):

                candidates[key] = candidate

        if len(candidates) >= 3:

            break

        time.sleep(1)

    # Cautam si in categorii daca nu am
    # gasit suficiente fotografii.

    if len(candidates) < 3:

        for query in queries[:2]:

            print(
                "[CAUTARE CATEGORII]",
                query,
            )

            pages = search_categories(query)

            total_pages += len(pages)

            for page in pages:

                candidate = evaluate_candidate(
                    page,
                    query,
                    required_concepts,
                    rejected,
                )

                if not candidate:
                    continue

                key = candidate["source_url"]

                previous = candidates.get(key)

                if (
                    not previous
                    or candidate["score"]
                    > previous["score"]
                ):

                    candidates[key] = candidate

            if len(candidates) >= 3:
                break

            time.sleep(1)

    result = sorted(
        candidates.values(),
        key=lambda item: item["score"],
        reverse=True,
    )

    print(
        "[TOTAL REZULTATE ANALIZATE]",
        total_pages,
    )

    print(
        "[CANDIDATI ACCEPTATI]",
        len(result),
    )

    print(
        "[DIAGNOSTIC RESPINGERI]",
        json.dumps(
            dict(rejected.most_common()),
            ensure_ascii=False,
        ),
    )

    return result


# ==================================================
# DESCARCAREA FOTOGRAFIILOR
# ==================================================

def download_image(url):

    if not safe_url(
        url,
        "upload.wikimedia.org",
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
                "Format imagine nepermis"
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


# ==================================================
# OPTIMIZARE WEBP
# ==================================================

def optimize_image(buffer):

    with Image.open(buffer) as original:

        if original.format not in {
            "JPEG", "PNG", "WEBP",
        }:

            raise ValueError(
                "Format neacceptat"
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
                "Imagine optimizata prea mare"
            )

        return output.getvalue()


# ==================================================
# BIBLIOTECA SI ATRIBUIREA
# ==================================================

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

    # Prioritate absoluta pentru fotografiile
    # existente, inclusiv cele proprii.

    if destination.exists():

        print(
            "[REUTILIZARE]",
            dish_name,
        )

        return "existing"

    queries = build_queries(
        dish_name,
        search_query,
    )

    if not queries:

        return "no_query"

    print(
        "\n[PREPARAT]",
        dish_name,
    )

    print(
        "[TERMENI]",
        json.dumps(
            queries,
            ensure_ascii=False,
        ),
    )

    candidates = find_best_images(
        queries
    )

    if not candidates:

        print(
            "[NICIO IMAGINE POTRIVITA]",
            dish_name,
        )

        return "not_found"

    if dry_run:

        for candidate in candidates[:3]:

            print(
                "[CANDIDAT]",
                candidate["title"],
                "|",
                candidate["license_name"],
                "| scor:",
                round(candidate["score"], 1),
                "|",
                candidate["source_url"],
            )

        return "candidate_found"

    for candidate in candidates[:MAX_CANDIDATES]:

        created = False

        try:

            buffer = download_image(
                candidate["download_url"]
            )

            image_bytes = optimize_image(
                buffer
            )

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
                "search_query":
                    candidate["search_query"],
                "relevance":
                    candidate["relevance"],
                "modifications":
                    "Resized and converted to WebP",
                "downloaded_at":
                    datetime.now(
                        timezone.utc
                    ).isoformat(),
            }

            # Pentru CC BY-SA pastram licenta
            # originala si pentru versiunea
            # optimizata.

            record["output_license"] = (
                candidate["license_name"]
            )

            destination.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            with destination.open("xb") as file:

                created = True

                file.write(image_bytes)

            manifest[key] = record

            save_manifest(manifest)

            print(
                "[SALVAT]",
                destination.name,
                round(
                    len(image_bytes) / 1024
                ),
                "KB",
            )

            return "downloaded"

        except Exception as error:

            print(
                "[CANDIDAT RESPINS]",
                type(error).__name__,
                str(error),
            )

            if created:

                destination.unlink(
                    missing_ok=True
                )

            manifest.pop(key, None)

    return "download_failed"


# ==================================================
# EXECUTIE
# ==================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--dish",
        help="Denumirea preparatului",
    )

    parser.add_argument(
        "--query",
        help="Termen de cautare",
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
        "\n[REZULTATE FINALE]"
    )

    print(
        json.dumps(
            results,
            ensure_ascii=False,
            indent=2,
        )
    )

    summary = Counter(
        results.values()
    )

    print(
        "[SUMAR]",
        json.dumps(
            dict(summary),
            ensure_ascii=False,
        ),
    )

    if any(
        result in {
            "error",
            "download_failed",
            "invalid",
        }
        for result in results.values()
    ):

        raise SystemExit(1)


if __name__ == "__main__":
    main()
