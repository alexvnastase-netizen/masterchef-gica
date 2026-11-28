
import re
import requests

from PIL import Image

from food_library import (
    ROOT,
    SupabaseBot,
    PENDING_FILE,
    PUBLISH_FILE,
    read_json,
    write_json,
    save_generation_queue,
)


# ==========================================
# MASTERCHEF GICA V5
# OWN IMAGE SYNCHRONIZATION
# ==========================================

OWN_DIR = ROOT / "images" / "own"

PUBLIC_BASE = (
    "https://alexvnastase-netizen.github.io/"
    "masterchef-gica/"
)

MAX_FILE_SIZE = 10 * 1024 * 1024


# ==========================================
# VALIDARE IMAGINE
# ==========================================

def validate_image(path):

    key = path.stem

    if not re.fullmatch(
        r"[a-z0-9]+(?:-[a-z0-9]+)*",
        key
    ):
        raise ValueError(
            "Invalid filename"
        )

    if len(key) > 200:
        raise ValueError(
            "Filename too long"
        )

    if path.stat().st_size > MAX_FILE_SIZE:

        raise ValueError(
            "Image exceeds maximum size"
        )

    with Image.open(path) as image:

        if image.format != "WEBP":

            raise ValueError(
                "Image must be WebP"
            )

        if min(image.size) < 300:

            raise ValueError(
                "Image resolution too small"
            )

        image.verify()

    return key


# ==========================================
# VERIFICARE GITHUB PAGES
# ==========================================

def verify_public_image(path):

    relative_path = (
        path.relative_to(ROOT).as_posix()
    )

    response = requests.get(
        PUBLIC_BASE + relative_path,
        timeout=30,
        allow_redirects=False
    )

    response.raise_for_status()

    if response.status_code != 200:

        raise RuntimeError(
            "Image not published yet"
        )

    if response.content != path.read_bytes():

        raise RuntimeError(
            "Public image mismatch"
        )

    return True


# ==========================================
# SINCRONIZARE SUPABASE
# ==========================================

def synchronize():

    if not OWN_DIR.exists():

        print("[OK] No own image folder")

        return

    files = sorted(
        OWN_DIR.glob("*.webp")
    )

    if not files:

        print("[OK] No own images to process")

        return

    bot = SupabaseBot()

    queue = read_json(
        PENDING_FILE,
        {}
    )

    publish_queue = read_json(
        PUBLISH_FILE,
        []
    )

    registered = set()

    errors = 0

    for path in files:

        print("[CHECK]", path.name)

        try:

            key = validate_image(path)

            verify_public_image(path)

            result = bot.rpc(
                "bot_register_own_image",
                {
                    "p_key": key
                }
            )

            if result is not True:

                print(
                    "[SKIP]",
                    key,
                    "No eligible database record"
                )

                continue

            registered.add(key)

            queue.pop(key, None)

            print(
                "[SUCCESS]",
                key,
                "Own image registered"
            )

        except Exception as error:

            errors += 1

            print(
                "[ERROR]",
                path.name,
                type(error).__name__
            )

    # Eliminam imaginile proprii
    # din coada de publicare Wikimedia.

    remaining_publish = [
        item for item in publish_queue

        if item.get("dish_key")
        not in registered
    ]

    write_json(
        PUBLISH_FILE,
        remaining_publish
    )

    # Actualizam lista imaginilor AI
    # si regeneram fisierul prompts.md.

    save_generation_queue(queue)

    print(
        "[SUMMARY]",
        len(registered),
        "own images confirmed"
    )

    print(
        "[SUMMARY]",
        len(queue),
        "images still in AI queue"
    )

    print(
        "[SUMMARY]",
        errors,
        "errors"
    )

    if errors:

        raise RuntimeError(
            "Some images could not be synchronized"
        )


if __name__ == "__main__":

    synchronize()
