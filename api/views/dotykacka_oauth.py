# api/views/oauth.py
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.utils.timezone import now
from urllib.parse import urlencode
from api.models.vendor_config import VendorConfig
from django.conf import settings

def dotykacka_login(request):
    config = VendorConfig.objects.get(vendor="dotykacka", active=True)

    query = urlencode({
        "client_id": config.api_key,
        "client_secret": config.api_secret,
        "scope": "*",
        "redirect_uri": config.extra_params.get("redirect_uri", ""),
        "state": "jesshotel-auth"
    })
    return redirect(f"{settings.API_ADMIN_CONNECT_URL}?{query}")

@csrf_exempt
def dotykacka_callback(request):
    refresh_token = request.GET.get("token")
    cloud_id = request.GET.get("cloudid")
    state = request.GET.get("state")

    if not refresh_token or not cloud_id:
        return JsonResponse({"error": "Missing token or cloudid"}, status=400)

    config = VendorConfig.objects.get(vendor="dotykacka", active=True)

    # Lưu lại vào extra_params
    config.extra_params["refresh_token"] = refresh_token
    config.extra_params["cloud_id"] = cloud_id
    config.token_updated = now()
    config.save(update_fields=["extra_params", "token_updated"])

    return JsonResponse({
        "status": "connected",
        "refresh_token": refresh_token,
        "cloud_id": cloud_id,
        "state": state
    })