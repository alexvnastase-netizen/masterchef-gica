
import os
import re
import json
import argparse

from pathlib import Path
from datetime import datetime, timezone

import requests

from food_images import (
    process_dish,
    load_manifest,
    slugify,
)


# ==========================================
# MASTERCHEF GICA V5
# SMART IMAGE LIBRARY
# ==========================================

ROOT = Path(__file__).resolve().parents[1]

PENDING_DIR = ROOT / "images" / "pending"

PENDING_FILE = (
    PENDING_DIR / "images-to-generate.json"
)

PROMPTS_FILE = PENDING_DIR / "prompts.md"

PUBLISH_FILE = PENDING_DIR / "publish-queue.json"

MAX_PER_RUN = 20

EXPECTED_URL = (
    "https://jgadxdzazgdoakdojgya.supabase.co"
)


# ==========================================
# CONECTARE SECURIZATA SUPABASE
# ==========================================

def required_env(*names):

    for name in names:

        value = os.environ.get(name, "").strip()

        if value:
            return value

    raise RuntimeError(
        "Missing secret: " + names[0]
    )


class SupabaseBot:

    def __init__(self):

        self.url = required_env(
            "SUPABASE_URL"
        ).rstrip("/")

        if self.url != EXPECTED_URL:
            raise RuntimeError(
                "Unexpected Supabase project"
            )

        self.key = required_env(
            "SUPABASE_PUBLISHABLE_KEY",
            "SUPABASE_ANON_KEY",
            "SUPABASE_KEY"
        )

        email = required_env(
            "SUPABASE_BOT_EMAIL",
            "FOOD_BOT_EMAIL"
        )

        password = required_env(
            "SUPABASE_BOT_PASSWORD",
            "FOOD_BOT_PASSWORD"
        )

        self.session = requests.Session()

        response = self.session.post(
            self.url + "/auth/v1/token",
            params={
                "grant_type": "password"
            },
            headers={
                "apikey": self.key
            },
            json={
                "email": email,
                "password": password
            },
            timeout=30
        )

        if response.status_code != 200:
            raise RuntimeError(
                "Bot authentication failed"
            )

        data = response.json()

        if data.get("user", {}).get("id") != (
            "1ce6a086-0a8b-4e5c-914f-3cd171aa2879"
        ):
            raise RuntimeError(
                "Unexpected bot identity"
            )

        self.session.headers.update({
            "apikey": self.key,
            "Authorization": (
                "Bearer " + data["access_token"]
            ),
            "Content-Type": "application/json"
        })

        print("[OK] Bot authenticated")


    def rpc(self, function, payload=None):

        response = self.session.post(
            self.url + "/rest/v1/rpc/" + function,
            json=payload or {},
            timeout=30
        )

        if not response.ok:
            raise RuntimeError(
                function
                + ": HTTP "
                + str(response.status_code)
            )

        return response.json()


    def pending_images(self):

        rows = self.rpc(
            "bot_pending_images"
        )

        if not isinstance(rows, list):
            raise RuntimeError(
                "Invalid pending queue"
            )

        return rows


# ==========================================
# FISIERE JSON
# ==========================================

def read_json(path, default):

    if not path.exists():
        return default

    return json.loads(
        path.read_text(encoding="utf-8")
    )


def write_text(path, content):

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if path.exists():

        if path.read_text(
            encoding="utf-8"
        ) == content:
            return

    temporary = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary.write_text(
        content,
        encoding="utf-8"
    )

    temporary.replace(path)


def write_json(path, data):

    write_text(
        path,
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            sort_keys=True
        ) + "\n"
    )


# ==========================================
# PROMPTURI PENTRU IMAGINI AI
# ==========================================

def create_prompt(dish_name):

    return (
        "Create a realistic professional food "
        "photograph of the following dish: "
        + dish_name
        + ". Homemade family dinner, realistic "
        "ingredients, appetizing presentation, "
        "natural soft daylight, neutral rustic "
        "ceramic plate, warm wooden table, "
        "subtle background blur, consistent "
        "Masterchef Gica food photography style, "
        "horizontal 4:3 composition, "
        "no text, no watermark, no people. "
        "Do not add unrelated main ingredients."
    )


def add_to_generation_queue(
    queue,
    key,
    name,
    status
):

    if key not in queue:

        queue[key] = {
            "dish_key": key,
            "dish_name": name,
            "first_seen": datetime.now(
                timezone.utc
            ).isoformat(),
            "prompt": create_prompt(name),
            "target_file": (
                "images/" + key + ".webp"
            )
        }

    queue[key]["status"] = status

    queue[key]["needs_ai_image"] = True


def save_generation_queue(queue):

    write_json(
        PENDING_FILE,
        queue
    )

    lines = [
        "# Masterchef Gica",
        "",
        "## Imagini AI necesare",
        ""
    ]

    active = [
        item for item in queue.values()
        if item.get("needs_ai_image")
    ]

    if not active:

        lines.append(
            "Nu exista imagini de generat."
        )

    for item in sorted(
        active,
        key=lambda x: x["dish_name"]
    ):

        lines.extend([
            "### " + item["dish_name"],
            "",
            "Status: " + item["status"],
            "",
            "Fisier: `" +
            item["target_file"] + "`",
            "",
            item["prompt"],
            "",
            "---",
            ""
        ])

    write_text(
        PROMPTS_FILE,
        "\n".join(lines) + "\n"
    )

    print(
        "[AI QUEUE]",
        len(active),
        "images required"
    )


# ==========================================
# VALIDAREA COZII SUPABASE
# ==========================================

def validate_job(job):

    key = str(job["dish_key"])
    name = str(job["dish_name"])

    if not re.fullmatch(
        r"[a-z0-9]+(?:-[a-z0-9]+)*",
        key
    ):
        raise ValueError(
            "Invalid dish key"
        )

    if slugify(name) != key:
        raise ValueError(
            "Dish key mismatch"
        )

    expected_path = (
        "images/" + key + ".webp"
    )

    if job["image_path"] != expected_path:
        raise ValueError(
            "Unexpected image path"
        )

    return key, name, expected_path


# ==========================================
# PROCESAREA IMAGINILOR LIPSA
# ==========================================

def prepare(bot):

    jobs = bot.pending_images()

    print(
        "[PENDING]",
        len(jobs)
    )

    queue = read_json(
        PENDING_FILE,
        {}
    )

    publish = []

    if not jobs:

        print(
            "[OK] No Wikimedia searches needed"
        )

    for job in jobs[:MAX_PER_RUN]:

        try:

            key, name, path = validate_job(
                job
            )

            add_to_generation_queue(
                queue,
                key,
                name,
                "awaiting_image"
            )

            destination = ROOT / path

            # Nu suprascriem fisiere existente.

            if destination.exists():

                print(
                    "[EXISTING]",
                    key
                )

                result = "existing"

            else:

                result = process_dish(
                    dish_name=name
                )

            manifest = load_manifest()

            record = manifest.get(key)

            if (
                destination.exists()
                and isinstance(record, dict)
                and record.get("source_type")
                == "wikimedia"
                and record.get("image_path")
                == path
            ):

                required = (
                    "source_url",
                    "author_name",
                    "license_name",
                    "license_url",
                    "search_query"
                )

                if not all(
                    record.get(field)
                    for field in required
                ):

                    queue[key]["status"] = (
                        "attribution_incomplete"
                    )

                    continue

                publish.append({
                    "image_id": job["image_id"],
                    "dish_key": key,
                    "image_path": path,
                    "source_url":
                        record["source_url"],
                    "author_name":
                        record["author_name"],
                    "license_name":
                        record["license_name"],
                    "license_url":
                        record["license_url"],
                    "search_query":
                        record["search_query"]
                })

                queue[key]["status"] = (
                    "temporary_image_prepared"
                )

            elif result == "existing":

                queue[key]["status"] = (
                    "existing_file_needs_review"
                )

            else:

                queue[key]["status"] = (
                    "no_suitable_image"
                )

            print(
                "[RESULT]",
                key,
                queue[key]["status"]
            )

        except Exception as error:

            print(
                "[ERROR]",
                type(error).__name__
            )

    save_generation_queue(queue)

    write_json(
        PUBLISH_FILE,
        publish
    )

    print(
        "[READY TO PUBLISH]",
        len(publish)
    )


# ==========================================
# ASOCIERE DUPA PUBLICAREA IN GITHUB
# ==========================================

def publish_images(bot):

    jobs = read_json(
        PUBLISH_FILE,
        []
    )

    queue = read_json(
        PENDING_FILE,
        {}
    )

    pending = {
        str(item["image_id"]): item
        for item in bot.pending_images()
    }

    remaining = []

    for job in jobs:

        key = job["dish_key"]

        if str(job["image_id"]) not in pending:

            print(
                "[SKIP] No longer pending:",
                key
            )

            continue

        try:

            current = pending[
                str(job["image_id"])
            ]

            _, _, expected_path = validate_job(
                current
            )

            if job["image_path"] != expected_path:
                raise RuntimeError(
                    "Image path mismatch"
                )

            local = ROOT / expected_path

            if not local.is_file():
                raise RuntimeError(
                    "Local image missing"
                )

            public_url = (
                "https://alexvnastase-netizen"
                ".github.io/masterchef-gica/"
                + expected_path
            )

            response = requests.get(
                public_url,
                timeout=30,
                allow_redirects=False
            )

            if (
                response.status_code != 200
                or response.content
                != local.read_bytes()
            ):
                raise RuntimeError(
                    "GitHub image not published yet"
                )

            result = bot.rpc(
                "bot_publish_image",
                {
                    "p_id": job["image_id"],
                    "p_source": job["source_url"],
                    "p_author": job["author_name"],
                    "p_license": job["license_name"],
                    "p_license_url":
                        job["license_url"],
                    "p_query": job["search_query"]
                }
            )

            if result is not True:
                raise RuntimeError(
                    "Image registration rejected"
                )

            if key in queue:

                queue[key]["status"] = (
                    "temporary_wikimedia"
                )

            print(
                "[PUBLISHED]",
                key
            )

        except Exception as error:

            remaining.append(job)

            print(
                "[RETRY LATER]",
                key,
                type(error).__name__
            )

    save_generation_queue(queue)

    write_json(
        PUBLISH_FILE,
        remaining
    )

    if remaining:

        raise RuntimeError(
            "Some images still need publishing"
        )


# ==========================================
# EXECUTIE
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--phase",
        choices=[
            "prepare",
            "publish"
        ],
        required=True
    )

    args = parser.parse_args()

    bot = SupabaseBot()

    if args.phase == "prepare":

        prepare(bot)

    else:

        publish_images(bot)


if __name__ == "__main__":

    main()
