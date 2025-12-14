# dotykacka_access_token.py
import requests
from django.utils.timezone import now
from django.conf import settings
from api.models import VendorConfig

def get_dotykacka_access_token(config):
    refresh_token = config.extra_params.get("refresh_token")
    cloud_id = config.extra_params.get("cloud_id")

    if not refresh_token or not cloud_id:
        raise Exception("Missing refresh_token or cloud_id in Dotykacka config")

    headers = {
        "Authorization": f"User {refresh_token}",
        "Content-Type": "application/json"
    }

    body = {"_cloudId": cloud_id}

    print("🔁 Requesting new access token from Dotykacka...")
    print("🔐 Refresh Token:", refresh_token)
    print("☁️ Cloud ID:", cloud_id)

    response = requests.post(
        f"{settings.API_TOKEN_URL}",
        headers=headers,
        json=body
    )

    print("📥 Response status:", response.status_code)
    print("📦 Response body:", response.text)

    response.raise_for_status()

    access_token = response.json().get("accessToken")
    if not access_token:
        raise Exception("No accessToken returned.")

    config.auth_token = access_token
    config.token_updated = now()
    config.save(update_fields=["auth_token", "token_updated"])

    return access_token

def get_vendor_config():
    return VendorConfig.objects.get(vendor="dotykacka", active=True)

def get_access_token(force_refresh=False):
    config = get_vendor_config()
    
    if force_refresh or not config.auth_token:
        token = get_dotykacka_access_token(config)
    else:
        token = config.auth_token

    return token, config.extra_params.get("cloud_id"), config