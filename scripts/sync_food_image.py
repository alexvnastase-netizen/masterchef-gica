
import os
import io
import json
import hashlib
import time
from pathlib import Path
from urllib.parse import urlparse
from uuid import UUID

import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent

DISH_KEY = "paste-bolognese"
DISH_NAME = "Paste bolognese"

IMAGE_PATH = "images/paste-bolognese.webp"
CREDITS_PATH = ROOT / "images/paste-bolognese.json"

PUBLIC_BASE = (
    "https://alexvnastase-netizen.github.io/"
    "masterchef-gica/"
)

EXPECTED_SUPABASE = (
    "https://jgadxdzazgdoakdojgya.supabase.co"
)

BOT_ID = "1ce6a086-0a8b-4e5c-914f-3cd171aa2879"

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

SECRET_NAMES = [
    "SUPABASE_URL",
    "SUPABASE_PUBLISHABLE_KEY",
    "SUPABASE_BOT_EMAIL",
    "SUPABASE_BOT_PASSWORD",
]


def fail(message):
    raise SystemExit(f"[ERROR] {message}")


def load_configuration():

    for name in SECRET_NAMES:
        if not os.environ.get(name):
            fail(f"Missing secret: {name}")

    url = os.environ["SUPABASE_URL"].rstrip("/")

    if url != EXPECTED_SUPABASE:
        fail("Unexpected Supabase project")

    key = os.environ["SUPABASE_PUBLISHABLE_KEY"]

    if not key.startswith("sb_publishable_"):
        fail("Only a publishable key is allowed")

    print("[OK] Required secrets configured")

    return url, key


def load_credits():

    image_file = ROOT / IMAGE_PATH

    if not image_file.is_file():
        fail("Local image is missing")

    if not CREDITS_PATH.is_file():
        fail("Attribution file is missing")

    credits = json.loads(
        CREDITS_PATH.read_text(encoding="utf-8")
    )

    if credits.get("dish_key") != DISH_KEY:
        fail("Unexpected dish key")

    if credits.get("dish_name") != DISH_NAME:
        fail("Unexpected dish name")

    if credits.get("image_path") != IMAGE_PATH:
        fail("Unexpected image path")

    if credits.get("source_type") != "wikimedia":
        fail("Unexpected image source")

    license_name = credits.get("license_name")

    if license_name not in LICENSES:
        fail("Unsupported image license")

    expected_license = (
        "https://creativecommons.org/licenses/"
        + LICENSES[license_name]
        + "/"
    )

    if credits.get("license_url") != expected_license:
        fail("Invalid license URL")

    author = credits.get("author_name")

    if not isinstance(author, str) or not author.strip():
        fail("Missing image author")

    source = urlparse(credits.get("source_url", ""))

    if (
        source.scheme != "https"
        or source.hostname != "commons.wikimedia.org"
        or source.username is not None
        or source.password is not None
        or not source.path.startswith("/wiki/File:")
    ):
        fail("Invalid Wikimedia source")

    with Image.open(image_file) as image:
        if image.format != "WEBP":
            fail("Unexpected image format")

        image.verify()

    print("[OK] Local image and attribution verified")

    return credits


def verify_public_image():

    local_bytes = (ROOT / IMAGE_PATH).read_bytes()

    expected_hash = hashlib.sha256(
        local_bytes
    ).hexdigest()

    public_url = (
        PUBLIC_BASE + IMAGE_PATH
        + "?v=" + expected_hash[:12]
    )

    for attempt in range(6):

        try:
            response = requests.get(
                public_url,
                timeout=25,
                allow_redirects=False
            )

            if response.status_code == 200:

                public_hash = hashlib.sha256(
                    response.content
                ).hexdigest()

                if public_hash == expected_hash:

                    with Image.open(
                        io.BytesIO(response.content)
                    ) as image:
                        image.verify()

                    print("[OK] Public image verified")
                    print("[OK] Public and local files match")

                    return

        except (
            requests.RequestException,
            OSError,
            ValueError
        ):
            pass

        print(
            f"[WAIT] Public image verification "
            f"{attempt + 1}/6"
        )

        if attempt < 5:
            time.sleep(15)

    fail("Public image unavailable or not identical")


def authenticate_bot(url, key):

    response = requests.post(
        url + "/auth/v1/token",
        params={"grant_type": "password"},
        headers={
            "apikey": key,
            "Content-Type": "application/json",
        },
        json={
            "email": os.environ["SUPABASE_BOT_EMAIL"],
            "password": os.environ[
                "SUPABASE_BOT_PASSWORD"
            ],
        },
        timeout=30,
        allow_redirects=False,
    )

    if response.status_code != 200:
        fail(
            "Bot authentication failed: HTTP "
            + str(response.status_code)
        )

    data = response.json()

    if data.get("user", {}).get("id") != BOT_ID:
        fail("Unexpected authenticated identity")

    token = data.get("access_token")

    if not token:
        fail("Missing access token")

    print("[OK] Bot authenticated")
    print("[OK] Bot identity verified")

    return {
        "apikey": key,
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
    }


def rpc(url, headers, function, payload):

    allowed_functions = {
        "bot_pending_images",
        "bot_publish_image",
    }

    if function not in allowed_functions:
        fail("RPC function not allowed")

    response = requests.post(
        url + "/rest/v1/rpc/" + function,
        headers=headers,
        json=payload,
        timeout=30,
        allow_redirects=False,
    )

    if response.status_code != 200:

        error_code = "unknown"

        try:
            error_code = response.json().get(
                "code", "unknown"
            )
        except ValueError:
            pass

        fail(
            f"{function}: HTTP "
            f"{response.status_code}; "
            f"code={error_code}"
        )

    return response.json()


def sync_image():

    url, key = load_configuration()

    credits = load_credits()

    verify_public_image()

    headers = authenticate_bot(url, key)

    pending = rpc(
        url,
        headers,
        "bot_pending_images",
        {},
    )

    if not isinstance(pending, list):
        fail("Unexpected pending images response")

    print(
        f"[OK] Pending food images: {len(pending)}"
    )

    matching = [
        item for item in pending
        if item.get("dish_key") == DISH_KEY
    ]

    if not matching:

        print("[SKIP] Target not in pending queue")
        print("[OK] No existing image overwritten")

        return

    if len(matching) != 1:
        fail("Multiple matching image records")

    target = matching[0]

    if target.get("image_path") != IMAGE_PATH:
        fail("Database image path mismatch")

    if target.get("dish_name") != DISH_NAME:
        fail("Database dish name mismatch")

    try:
        image_id = str(UUID(target["image_id"]))
    except (KeyError, ValueError, TypeError):
        fail("Invalid image record identifier")

    print("[OK] Target: Paste bolognese")

    result = rpc(
        url,
        headers,
        "bot_publish_image",
        {
            "p_id": image_id,
            "p_source": credits["source_url"],
            "p_author": credits["author_name"],
            "p_license": credits["license_name"],
            "p_license_url": credits["license_url"],
            "p_query": credits.get("search_query", ""),
        },
    )

    if result is not True:
        fail("Supabase did not confirm the update")

    print("[OK] Image registered in Supabase")
    print("[OK] Attribution saved")

    remaining = rpc(
        url,
        headers,
        "bot_pending_images",
        {},
    )

    if not isinstance(remaining, list):
        fail("Unexpected verification response")

    if any(
        item.get("image_id") == image_id
        for item in remaining
    ):
        fail("Image is still pending")

    print("[OK] Target removed from pending queue")

    print(
        "[SUCCESS] Paste bolognese image "
        "associated successfully"
    )


if __name__ == "__main__":
    try:
        sync_image()

    except requests.RequestException:
        fail("Network request failed")

    except (OSError, ValueError, KeyError, TypeError):
        fail("Image or attribution data is invalid")
