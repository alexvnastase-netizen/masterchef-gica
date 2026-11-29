
import argparse
import base64
import json
import os
import sys

from urllib.parse import urlsplit

import requests

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from pywebpush import webpush, WebPushException


BOT_USER_ID = "1ce6a086-0a8b-4e5c-914f-3cd171aa2879"

ALLOWED_PROVIDERS = {
    "android": "fcm.googleapis.com",
    "ios": "web.push.apple.com",
}

MAX_DEVICES = 20
TIMEOUT = 20


# ==========================================
# SECURITATE HTTP
# ==========================================

class SafeSession(requests.Session):

    def __init__(self):
        super().__init__()
        self.trust_env = False

    def request(self, method, url, **kwargs):
        kwargs["allow_redirects"] = False
        kwargs.setdefault("timeout", TIMEOUT)

        return super().request(
            method,
            url,
            **kwargs
        )


# ==========================================
# CONFIGURARE
# ==========================================

def required_env(name):

    value = os.environ.get(name, "").strip()

    if not value:
        raise RuntimeError(
            f"Configuratie lipsa: {name}"
        )

    return value


def load_config():

    return {
        "supabase_url": required_env(
            "SUPABASE_URL"
        ).rstrip("/"),

        "supabase_key": required_env(
            "SUPABASE_PUBLISHABLE_KEY"
        ),

        "bot_email": required_env(
            "SUPABASE_BOT_EMAIL"
        ),

        "bot_password": required_env(
            "SUPABASE_BOT_PASSWORD"
        ),

        "vapid_public": required_env(
            "VAPID_PUBLIC_KEY"
        ),

        "vapid_private": required_env(
            "VAPID_PRIVATE_KEY"
        ),

        "vapid_subject": required_env(
            "VAPID_SUBJECT"
        ),
    }


# ==========================================
# VALIDARE CHEI VAPID
# ==========================================

def encode_base64(value):

    return base64.urlsafe_b64encode(
        value
    ).decode("ascii").rstrip("=")


def prepare_vapid(config):

    try:

        private_key = serialization.load_pem_private_key(
            config["vapid_private"].encode("utf-8"),
            password=None
        )

        if not isinstance(
            private_key,
            ec.EllipticCurvePrivateKey
        ):
            raise ValueError()

        if not isinstance(
            private_key.curve,
            ec.SECP256R1
        ):
            raise ValueError()

        public_bytes = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint
        )

        calculated_public = encode_base64(
            public_bytes
        )

        if calculated_public != config["vapid_public"].rstrip("="):
            raise RuntimeError(
                "Cheile VAPID nu formeaza o pereche valida."
            )

        private_number = (
            private_key.private_numbers().private_value
        )

        raw_private = private_number.to_bytes(
            32,
            byteorder="big"
        )

        return encode_base64(raw_private)

    except RuntimeError:
        raise

    except Exception:
        raise RuntimeError(
            "Cheia privata VAPID nu este valida."
        ) from None


# ==========================================
# AUTENTIFICARE SUPABASE BOT
# ==========================================

def authenticate_bot(config, session):

    response = session.post(
        config["supabase_url"]
        + "/auth/v1/token?grant_type=password",

        headers={
            "apikey": config["supabase_key"],
            "Content-Type": "application/json",
        },

        json={
            "email": config["bot_email"],
            "password": config["bot_password"],
        },

        timeout=TIMEOUT
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Autentificare bot esuata: HTTP {response.status_code}"
        )

    data = response.json()

    user_id = data.get("user", {}).get("id")

    if user_id != BOT_USER_ID:
        raise RuntimeError(
            "Contul autentificat nu este botul autorizat."
        )

    token = data.get("access_token")

    if not token:
        raise RuntimeError(
            "Tokenul botului lipseste."
        )

    print("[OK] Bot autentificat")

    return token


# ==========================================
# CITIRE DISPOZITIVE
# ==========================================

def get_devices(config, session, token):

    response = session.post(
        config["supabase_url"]
        + "/rest/v1/rpc/bot_push_devices",

        headers={
            "apikey": config["supabase_key"],
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },

        json={},

        timeout=TIMEOUT
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Citire dispozitive esuata: HTTP {response.status_code}"
        )

    devices = response.json()

    if not isinstance(devices, list):
        raise RuntimeError(
            "Lista dispozitivelor nu este valida."
        )

    if len(devices) > MAX_DEVICES:
        raise RuntimeError(
            "Limita dispozitivelor a fost depasita."
        )

    print(
        f"[OK] Dispozitive active: {len(devices)}"
    )

    return devices


# ==========================================
# NOTIFICATION SYNC DATABASE
# ==========================================

def create_test_notifications(config, session, token):

    run_id = required_env("GITHUB_RUN_ID")

    if (
        not run_id.isascii()
        or not run_id.isdigit()
        or len(run_id) > 30
    ):
        raise RuntimeError(
            "Identificator GitHub Run invalid."
        )

    event_key = f"push_test_{run_id}"

    response = session.post(
        config["supabase_url"]
        + "/rest/v1/rpc/bot_create_push_test",

        headers={
            "apikey": config["supabase_key"],
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },

        json={
            "p_event_key": event_key
        },

        timeout=TIMEOUT
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Salvare notificari esuata: HTTP {response.status_code}"
        )

    data = response.json()

    if (
        not isinstance(data, list)
        or len(data) != 1
        or not isinstance(data[0], dict)
    ):
        raise RuntimeError(
            "Raspuns invalid Notification Sync."
        )

    created = data[0].get("created_count")

    if type(created) is not int or not 0 <= created <= 2:
        raise RuntimeError(
            "Numar invalid de notificari create."
        )

    print(
        f"[OK] Notificari salvate: {created}"
    )

    return created


# ==========================================
# VALIDARE ABONAMENTE PUSH
# ==========================================

def validate_device(device):

    try:

        platform = device.get("platform")

        expected_host = ALLOWED_PROVIDERS.get(
            platform
        )

        if not expected_host:
            return False

        endpoint = device.get("endpoint", "")

        if not isinstance(endpoint, str):
            return False

        if len(endpoint) > 4096:
            return False

        if not endpoint.isascii():
            return False

        if "\\" in endpoint:
            return False

        if any(
            ord(char) <= 32 or ord(char) == 127
            for char in endpoint
        ):
            return False

        url = urlsplit(endpoint)

        if url.scheme != "https":
            return False

        if url.netloc != expected_host:
            return False

        if url.username or url.password:
            return False

        if url.port not in (None, 443):
            return False

        if not url.path or url.path == "/":
            return False

        if url.fragment:
            return False

        if not device.get("p256dh"):
            return False

        if not device.get("auth_key"):
            return False

        return True

    except Exception:
        return False


# ==========================================
# EXPEDIERE NOTIFICARE
# ==========================================

def send_notification(
    device,
    config,
    vapid_private,
    session
):

    platform = device["platform"]

    payload = {
        "type": "system",
        "target_page": "notifications",
    }

    subscription = {
        "endpoint": device["endpoint"],

        "keys": {
            "p256dh": device["p256dh"],
            "auth": device["auth_key"],
        },
    }

    try:

        response = webpush(
            subscription_info=subscription,

            data=json.dumps(
                payload,
                ensure_ascii=False
            ),

            vapid_private_key=vapid_private,

            vapid_claims={
                "sub": config["vapid_subject"],
            },

            content_encoding="aes128gcm",

            ttl=300,

            timeout=TIMEOUT,

            requests_session=session,
        )

        status = response.status_code

        if 200 <= status < 300:

            print(
                f"[OK] {platform}: notificare acceptata"
            )

            return "success"

        print(
            f"[ERROR] {platform}: HTTP {status}"
        )

        return "failed"

    except WebPushException as error:

        response = error.response

        status = (
            response.status_code
            if response is not None
            else None
        )

        if status in (404, 410):

            print(
                f"[EXPIRED] {platform}: abonament expirat"
            )

            return "expired"

        print(
            f"[ERROR] {platform}: HTTP {status or 'unknown'}"
        )

        return "failed"

    except Exception:

        print(
            f"[ERROR] {platform}: expediere esuata"
        )

        return "failed"


# ==========================================
# MOTOR PRINCIPAL
# ==========================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--send",
        action="store_true",
        help="Trimite efectiv notificarea de test"
    )

    args = parser.parse_args()

    print("=" * 50)
    print("MASTERCHEF GICA - NOTIFICATION SYNC ENGINE")
    print("=" * 50)

    if args.send:
        print("Mode: LIVE TEST")
    else:
        print("Mode: DRY RUN - fara expediere")

    config = load_config()

    vapid_private = prepare_vapid(config)

    print("[OK] Pereche VAPID validata")

    with SafeSession() as session:

        token = authenticate_bot(
            config,
            session
        )

        devices = get_devices(
            config,
            session,
            token
        )

        if not devices:
            raise RuntimeError(
                "Nu exista dispozitive active."
            )

        valid_devices = []

        invalid = 0

        for device in devices:

            if not validate_device(device):

                invalid += 1

                print(
                    "[BLOCKED] Abonament nevalid"
                )

                continue

            valid_devices.append(device)

            print(
                f"[OK] Furnizor valid: {device['platform']}"
            )

        if invalid:
            raise RuntimeError(
                "Exista abonamente nevalide. Expediere blocata."
            )

        if not valid_devices:
            raise RuntimeError(
                "Nu exista abonamente valide."
            )

        # DRY RUN - fara modificari in baza de date

        if not args.send:

            print("=" * 50)
            print("DRY RUN FINALIZAT")
            print(f"Dispozitive valide: {len(valid_devices)}")
            print("Notificari salvate: 0")
            print("Notificari trimise: 0")
            print("=" * 50)

            return 0

        # Validare configuratie test

        platforms = sorted(
            device["platform"]
            for device in valid_devices
        )

        if platforms != ["android", "ios"]:
            raise RuntimeError(
                "Testul necesita un Android si un iPhone."
            )

        # Salvare notificari in Supabase

        created = create_test_notifications(
            config,
            session,
            token
        )

        if created == 0:

            print(
                "[INFO] Nicio notificare noua. Expediere anulata."
            )

            return 0

        if created != 2:
            raise RuntimeError(
                "Testul necesita doua conturi eligibile."
            )

        # Expediere Web Push

        success = 0
        failed = 0
        expired = 0

        for device in valid_devices:

            result = send_notification(
                device,
                config,
                vapid_private,
                session
            )

            if result == "success":
                success += 1

            elif result == "expired":
                expired += 1

            else:
                failed += 1

        # Raport final

        print("=" * 50)
        print("REZULTAT NOTIFICATION SYNC")
        print(f"Notificari salvate: {created}")
        print(f"Dispozitive: {len(valid_devices)}")
        print(f"Acceptate: {success}")
        print(f"Esuate: {failed}")
        print(f"Expirate: {expired}")
        print("=" * 50)

        return 0 if not failed and not expired else 1


# ==========================================
# START
# ==========================================

if __name__ == "__main__":

    try:

        sys.exit(main())

    except RuntimeError as error:

        print(f"[ERROR] {error}")

        sys.exit(1)

    except Exception:

        print(
            "[ERROR] Eroare neasteptata Web Push Engine"
        )

        sys.exit(1)
