from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse, HttpResponseNotAllowed
from django.conf import settings
from api.models.vendor_config import VendorConfig, AuthType
from api.utils.dotykacka_access_token import get_dotykacka_access_token
import requests
import base64
import json

@method_decorator(csrf_exempt, name='dispatch')
class HandleAPIProxyView(View):

    def dispatch(self, request, *args, **kwargs):
        if request.method not in ['GET', 'POST', 'PUT', 'DELETE']:
            return HttpResponseNotAllowed(['GET', 'POST', 'PUT', 'DELETE'])
        return super().dispatch(request, *args, **kwargs)

    def _prepare_request(self, request, vendor, action):
        try:
            config = VendorConfig.objects.get(vendor=vendor, active=True)
        except VendorConfig.DoesNotExist:
            return None, JsonResponse({'error': 'Vendor not found or inactive'}, status=404)

        headers = config.extra_headers or {}
        params = request.GET.copy()
        data = None
        endpoint = None

        # Auth logic
        if config.auth_type == AuthType.BEARER:
            token = config.auth_token or get_dotykacka_access_token(config)
            headers["Authorization"] = f"Bearer {token}"

        elif config.auth_type == AuthType.BASIC:
            if vendor == "egroupware":
                user = getattr(request, "user", None)
                if not user or not user.is_authenticated:
                    return None, JsonResponse({"error": "EGroupware requires authenticated user"}, status=401)

                username = request.user.username
                token = settings.EGROUPWARE_CREDENTIALS.get('password')
                if not token:
                    return None, JsonResponse({"error": "Missing EGroupware token for user"}, status=403)

                auth = base64.b64encode(f"{username}:{token}".encode()).decode()
                headers["Authorization"] = f"Basic {auth}"

                endpoint = f"{config.base_url.rstrip('/')}/{username}/{action.lstrip('/')}"
            else:
                auth = base64.b64encode(f"{config.api_key}:{config.api_secret}".encode()).decode()
                headers["Authorization"] = f"Basic {auth}"

        elif config.auth_type == AuthType.APIKEY:
            params["api_token"] = config.api_key

        if vendor != "dotykacka":
            for k, v in (config.extra_params or {}).items():
                params.setdefault(k, v)

        if not endpoint:
            # Nếu là dotykacka, tự thêm cloud_id
            if vendor == "dotykacka":
                cloud_id = config.extra_params.get("cloud_id")
                if not cloud_id:
                    return None, JsonResponse({'error': 'Dotykacka cloud_id missing'}, status=400)
                action = action.lstrip('/')
                endpoint = f"{config.base_url.rstrip('/')}/clouds/{cloud_id}/{action}"
            else:
                endpoint = f"{config.base_url.rstrip('/')}/{action.lstrip('/')}"

        if request.method in ['POST', 'PUT']:
            try:
                data = json.loads(request.body.decode())
                headers["Content-Type"] = "application/pretty+json"
            except Exception:
                data = {}

        return {
            "config": config,
            "endpoint": endpoint,
            "headers": headers,
            "params": params,
            "data": data,
        }, None

    def _forward(self, method, req, retry=True):
        try:
            response = requests.request(
                method,
                req["endpoint"],
                params=req["params"],
                json=req["data"],
                headers=req["headers"],
                timeout=10,
            )

            if response.status_code in [401, 403] and retry and req["config"].auth_type == AuthType.BEARER:
                token = get_dotykacka_access_token(req["config"])
                req["headers"]["Authorization"] = f"Bearer {token}"
                return self._forward(method, req, retry=False)

            response.raise_for_status()
            if response.status_code == 204:
                return JsonResponse({}, status=204)
            return JsonResponse(response.json(), safe=False, status=response.status_code)

        except requests.exceptions.HTTPError as e:
            return JsonResponse({'error': 'API error', 'detail': str(e)}, status=response.status_code)
        except requests.exceptions.RequestException as e:
            return JsonResponse({'error': 'Connection error', 'detail': str(e)}, status=500)

    def get(self, request, vendor, action):
        req, error = self._prepare_request(request, vendor, action)
        if error: return error
        return self._forward("GET", req)

    def post(self, request, vendor, action):
        req, error = self._prepare_request(request, vendor, action)
        if error: return error
        return self._forward("POST", req)

    def put(self, request, vendor, action):
        req, error = self._prepare_request(request, vendor, action)
        if error: return error
        return self._forward("PUT", req)

    def delete(self, request, vendor, action):
        req, error = self._prepare_request(request, vendor, action)
        if error: return error
        return self._forward("DELETE", req)