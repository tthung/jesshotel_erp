# nem/views/api_przelewy24.py
import json, uuid, hashlib, logging, requests
from urllib.parse import quote
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.core.cache import cache
from django.utils.timezone import now
from django.db import transaction

from nem.models import Table, OrderItem, Guest, TableBill
from nem.serializers import OrderItemSerializer

logger = logging.getLogger(__name__)

# -------------------------------
# Config helpers
# -------------------------------

FRONTEND_BASE = getattr(settings, "NEM_FRONTEND_BASE_URL", "https://jesshotel.eu")
P24_BASE_API = settings.PRZELEWY24["base_url"]
P24_MERCHANT_ID = int(settings.PRZELEWY24["merchant_id"])
P24_POS_ID = int(settings.PRZELEWY24["pos_id"])
P24_API_KEY = settings.PRZELEWY24["api_key"]
P24_CRC = settings.PRZELEWY24["crc"]

# ✅ luôn dùng Online trên POS
DOTY_ONLINE_PAYMENT_ID = 900000019

# -------------------------------
# Sign helpers (đúng theo docs P24)
# -------------------------------

def _p24_sign_register(session_id, merchant_id, amount, currency, crc_key):
    data = {
        "sessionId": str(session_id),
        "merchantId": int(merchant_id),
        "amount": int(amount),
        "currency": str(currency),
        "crc": str(crc_key),
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha384(payload.encode("utf-8")).hexdigest()

def _p24_sign_verify(session_id, order_id, amount, currency, crc_key):
    data = {
        "sessionId": str(session_id),
        "orderId": int(order_id),
        "amount": int(amount),
        "currency": str(currency),
        "crc": str(crc_key),
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha384(payload.encode("utf-8")).hexdigest()


# -------------------------------
# Utils
# -------------------------------

def _next_session_id_for_table(table_id: int) -> str:
    return f"bill-table-{table_id}-{uuid.uuid4()}"

def _safe_json_or_form(request):
    try:
        if request.body:
            return json.loads(request.body.decode("utf-8"))
    except Exception:
        pass
    data = {}
    try:
        data.update(getattr(request, "POST", {}).dict() if hasattr(request, "POST") else {})
    except Exception:
        pass
    try:
        data.update(getattr(request, "GET", {}).dict() if hasattr(request, "GET") else {})
    except Exception:
        pass
    return data

def _build_urls(request, table_name: str, session_id: str):
    frontend_url = f"{FRONTEND_BASE}/nemw/{table_name}"
    return_path = f"{reverse('nem:payment_return')}?sid={session_id}&redirect={quote(frontend_url)}"
    status_path = f"{reverse('nem:payment_status')}?redirect={quote(frontend_url)}"
    return request.build_absolute_uri(return_path), request.build_absolute_uri(status_path)

def _verify_with_p24(session_id: str, order_id: int, amount: int, currency: str = "PLN"):
    sign = _p24_sign_verify(session_id, order_id, amount, currency, P24_CRC)
    payload = {
        "merchantId": P24_MERCHANT_ID,
        "posId": P24_POS_ID,
        "sessionId": session_id,
        "amount": int(amount),
        "currency": currency,
        "orderId": int(order_id),
        "sign": sign,
    }
    auth = (str(P24_POS_ID), P24_API_KEY)
    url = f"{P24_BASE_API}/transaction/verify"
    r = requests.put(url, json=payload, auth=auth, timeout=20)
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text}
    ok = (r.status_code == 200 and data.get("data", {}).get("status") == "success")
    if ok:
        logger.info("P24 VERIFY OK | orderId=%s amount=%s", order_id, amount)
    else:
        logger.warning("P24 VERIFY FAIL | code=%s req=%s res=%s", r.status_code, payload, data)
    return ok, data


def _close_dotykacka_order(table, tablebill, payment_method_id: int = DOTY_ONLINE_PAYMENT_ID):
    if not getattr(table, "dotykacka_table", None) or not getattr(tablebill, "pos_order_id", None):
        return {"status": "skip", "reason": "No linked POS order"}

    from api.utils.dotykacka_access_token import get_access_token
    access_token, cloud_id, _ = get_access_token()
    if not access_token:
        access_token, cloud_id, _ = get_access_token(force_refresh=True)

    api_url = f"{settings.DOTYKACKA_API_URL}{cloud_id}/branches/{table.dotykacka_table.branch_id}/pos-actions"
    headers = {"Authorization": f"Bearer {access_token}"}
    payload = {
        "action": "order/issue-and-pay",
        "order-id": int(tablebill.pos_order_id),
        "payment-method-id": int(payment_method_id),
        "print-type": "local",
        "take-away": False,
        "print-config": {},
    }

    r = requests.post(api_url, json=payload, headers=headers, timeout=20)
    try:
        result = r.json()
    except Exception:
        result = {"raw": r.text}
    logger.info("DOTY ISSUE-PAY | status=%s res=%s", r.status_code, result)

    if r.status_code == 403 and isinstance(result, dict) and result.get("reason") == "ACCESS_TOKEN_EXPIRED":
        access_token, cloud_id, _ = get_access_token(force_refresh=True)
        headers = {"Authorization": f"Bearer {access_token}"}
        r = requests.post(api_url, json=payload, headers=headers, timeout=20)
        try:
            result = r.json()
        except Exception:
            result = {"raw": r.text}
        logger.info("DOTY ISSUE-PAY RETRY | status=%s res=%s", r.status_code, result)

    return {"status_code": r.status_code, "result": result}


# -------------------------------
# Finalize bill
# -------------------------------

@transaction.atomic
def _finalize_bill_after_success(session_id: str, request):
    # Lấy table_id từ sessionId "bill-table-{table_id}-{uuid}"
    parts = session_id.split("-")
    if len(parts) < 3:
        raise ValueError("Invalid sessionId format")
    table_id = int(parts[2])

    table = get_object_or_404(Table, id=table_id)

    # Idempotent: nếu đã có bill theo session_id thì trả về luôn
    existed = TableBill.objects.filter(pz24_session_id=session_id).order_by("-id").first()
    if existed:
        logger.info("Finalize skipped (already done) | pz24_session_id=%s", session_id)
        redirect_url = f"{FRONTEND_BASE}/nemw/{table.name}"
        return existed, redirect_url

    host = Guest.objects.filter(table=table, is_host=True, is_active=True, is_billed=False).first()

    items = OrderItem.objects.select_for_update().filter(table=table, is_billed=False, delete=False)
    total = 0.0
    total_discount = 0.0
    for item in items:
        serializer = OrderItemSerializer(item)
        price = float(item.price_gross)
        discounted = float(serializer.data.get("price_after_discount") or price)
        qty = item.quantity
        total += price * qty
        total_discount += discounted * qty
        item.is_billed = True
        item.save()

    billing = cache.get(f"p24:billing:{session_id}") or {}

    # Dùng lại bill đang mở nếu có (để giữ pos_order_id)
    tablebill = TableBill.objects.filter(table=table, is_active=True).order_by('-id').first()
    if not tablebill:
        tablebill = TableBill(
            table=table,
            host=host,
            is_payment=True,
            is_active=True,  # sẽ set False phía dưới
            created_at=now(),
            updated_at=now(),
            issue_by=request.user if getattr(request, "user", None) and request.user.is_authenticated else None,
            created_by=request.user if getattr(request, "user", None) and request.user.is_authenticated else None,
            updated_by=request.user if getattr(request, "user", None) and request.user.is_authenticated else None,
        )

    # Cập nhật bill
    tablebill.pz24_session_id = session_id
    tablebill.total_price = round(total, 2)
    tablebill.total_price_discount = round(total_discount, 2)
    if host and not tablebill.host:
        tablebill.host = host

    # ĐÓNG bill trên hệ thống
    tablebill.is_payment = True
    tablebill.is_active = False
    # fill thông tin khách
    tablebill.customer_full_name = billing.get("customer_full_name", "")
    tablebill.customer_email = billing.get("customer_email", "")
    tablebill.customer_phone = billing.get("customer_phone", "")
    tablebill.customer_address = billing.get("customer_address", "")
    tablebill.company_name = billing.get("company_name", "")
    tablebill.tax_id = billing.get("tax_id", "")
    tablebill.invoice_needed = billing.get("invoice_needed", False)
    tablebill.save()

    # Đóng trên Dotykačka nếu có POS order
    try:
        pos_result = _close_dotykacka_order(table, tablebill, payment_method_id=DOTY_ONLINE_PAYMENT_ID)
        if hasattr(tablebill, "pos_close_result"):
            tablebill.pos_close_result = json.dumps(pos_result)
            tablebill.save(update_fields=["pos_close_result"])
    except Exception as e:
        logger.warning("DOTY issue-pay error: %s", e)

    # Đánh dấu guest
    Guest.objects.filter(table=table).update(is_billed=True, is_active=False, is_host=False)

    redirect_url = f"{FRONTEND_BASE}/nemw/{table.name}"
    return tablebill, redirect_url


# -------------------------------
# 1) Register & redirect
# -------------------------------

@csrf_exempt
def create_payment(request, table_id):
    if request.method == "POST":
        try:
            body = json.loads(request.body or "{}")
        except Exception:
            body = {}
    else:
        body = {}

    customer_email = (body.get("email") or "").strip()
    firstname      = (body.get("firstname") or "").strip()
    lastname       = (body.get("lastname") or "").strip()
    full_name      = (body.get("full_name") or "").strip() or f"{firstname} {lastname}".strip()
    phone          = (body.get("phone") or "").strip()
    address        = (body.get("address") or "").strip()
    company_name   = (body.get("company_name") or "").strip()
    tax_id         = (body.get("tax_id") or "").strip()
    invoice_needed = bool(body.get("invoice_needed"))

    if not customer_email:
        return JsonResponse({"error": "Email is required"}, status=400)

    table = get_object_or_404(Table, pk=table_id)
    items = OrderItem.objects.filter(table=table, is_billed=False, delete=False)
    if not items.exists():
        return JsonResponse({"error": "No unpaid items for this table."}, status=400)

    total_price = 0.0
    for item in items:
        sd = OrderItemSerializer(item).data
        price = float(sd.get("price_after_discount") or sd["price_gross"])
        total_price += price * item.quantity
    amount = int(round(total_price * 100))
    if amount <= 0:
        return JsonResponse({"error": "Invalid amount for payment"}, status=400)

    host = Guest.objects.filter(table=table, is_host=True, is_billed=False, is_active=True, is_cancel=False).first()
    if not host:
        return JsonResponse({"error": "Host not found or not active"}, status=400)

    session_id = _next_session_id_for_table(table.id)

    sign = _p24_sign_register(session_id, P24_MERCHANT_ID, amount, "PLN", P24_CRC)
    return_url, status_url = _build_urls(request, table.name, session_id)

    payload = {
        "merchantId": P24_MERCHANT_ID,
        "posId": P24_POS_ID,
        "sessionId": session_id,
        "amount": amount,
        "currency": "PLN",
        "description": f"Payment for {table.name}",
        "email": customer_email,
        "client": full_name or (f"{host.firstname} {host.lastname}".strip()),
        "country": "PL",
        "language": "pl",
        "urlReturn": return_url,
        "urlStatus": status_url,
        "regulationAccept": True,
        "sign": sign,
    }

    logger.info("[P24 register] urlReturn=%s urlStatus=%s", payload["urlReturn"], payload["urlStatus"])

    auth = (str(P24_POS_ID), P24_API_KEY)
    r = requests.post(f"{P24_BASE_API}/transaction/register", json=payload, auth=auth, timeout=20)
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text}

    if r.status_code == 200 and "data" in data and "token" in data["data"]:
        token = data["data"]["token"]
        cache.set(f"p24:billing:{session_id}", {
            "customer_full_name": full_name,
            "customer_email": customer_email,
            "customer_phone": phone,
            "customer_address": address,
            "company_name": company_name,
            "tax_id": tax_id,
            "invoice_needed": invoice_needed,
            "amount": amount,
            "currency": "PLN",
        }, timeout=30 * 60)
        return JsonResponse({"redirect_url": f"https://secure.przelewy24.pl/trnRequest/{token}"})

    logger.warning("P24 register failed | code=%s res=%s", r.status_code, data)
    return JsonResponse({"error": data}, status=400)


# -------------------------------
# 2) Webhook urlStatus (prod/tunnel)
# -------------------------------

@csrf_exempt
def payment_status(request):
    payload = _safe_json_or_form(request)
    try:
        session_id = payload["sessionId"]
        order_id   = int(payload["orderId"])
        amount     = int(payload["amount"])
        currency   = payload.get("currency", "PLN")
    except KeyError:
        return JsonResponse({"error": "Missing fields in payload"}, status=400)

    # Idempotent short-circuit
    if TableBill.objects.filter(pz24_session_id=session_id, pz24_order_id=order_id).exists():
        cache.set(f"p24:verified:{session_id}", 1, timeout=10 * 60)
        return JsonResponse({"status": "success"})

    ok, verify_json = _verify_with_p24(session_id, order_id, amount, currency)
    if ok:
        try:
            bill, _ = _finalize_bill_after_success(session_id, request)
            bill.pz24_order_id = order_id
            bill.save(update_fields=["pz24_order_id"])
            cache.set(f"p24:verified:{session_id}", 1, timeout=10 * 60)
        except Exception as e:
            logger.exception("Finalize failed after verify: %s", e)
            return JsonResponse({"status": "ok_but_finalize_failed", "detail": str(e)})
        return JsonResponse({"status": "success"})
    return JsonResponse({"status": "invalid", "verify": verify_json}, status=400)


# -------------------------------
# 3) urlReturn (local/dev): cố gắng verify nếu đủ dữ liệu, nếu không thì pending
# -------------------------------

@csrf_exempt
def payment_return(request):
    q = _safe_json_or_form(request)
    redirect_url = q.get("redirect", f"{FRONTEND_BASE}/")
    sid = q.get("sid") or q.get("sessionId")

    # Nếu webhook/manual đã verify trước
    if sid and (cache.get(f"p24:verified:{sid}") or TableBill.objects.filter(pz24_session_id=sid).exists()):
        return render(request, "nem/payment_result.html", {
            "status": "success",
            "messages": ["✅ Thank you! Your payment was successful."],
            "redirect_url": redirect_url
        })

    # Thử đọc từ form redirect (BLIK) hoặc query
    txid = q.get("TxID") or q.get("txid") or q.get("orderId")
    amount_str = q.get("Amount") or q.get("amount")
    currency = q.get("Currency") or q.get("currency") or "PLN"

    # fallback lấy amount/currency từ cache lúc register
    if sid and (amount_str is None or not str(amount_str).strip()):
        cached = cache.get(f"p24:billing:{sid}") or {}
        if amount_str is None and "amount" in cached:
            amount_str = str(cached["amount"])
        if not currency and "currency" in cached:
            currency = cached["currency"]

    # Nếu đủ dữ liệu => verify ngay (tiện cho dev/tunnel)
    if sid and txid and amount_str:
        try:
            order_id = int(str(txid).strip())
            amount = int(str(amount_str).strip())  # phải là grosze
            ok, _ = _verify_with_p24(sid, order_id, amount, currency)
        except Exception:
            ok = False

        if ok:
            try:
                bill, redirect_url2 = _finalize_bill_after_success(sid, request)
                bill.pz24_order_id = order_id
                bill.save(update_fields=["pz24_order_id"])
                cache.set(f"p24:verified:{sid}", 1, timeout=10 * 60)
                if redirect_url2:
                    redirect_url = redirect_url2
            except Exception:
                return render(request, "nem/payment_result.html", {
                    "status": "pending",
                    "messages": ["⏳ Payment verified. Finalizing your bill…"],
                    "redirect_url": redirect_url
                })

            return render(request, "nem/payment_result.html", {
                "status": "success",
                "messages": ["✅ Thank you! Your payment was successful."],
                "redirect_url": redirect_url
            })

    # Không đủ dữ liệu (thường xảy ra ở prod do rely webhook) → pending
    return render(request, "nem/payment_result.html", {
        "status": "pending",
        "messages": ["⏳ Returning from bank. Waiting for confirmation…"],
        "redirect_url": redirect_url
    })


# -------------------------------
# 4) Manual finalize (LOCAL) — chỉ bật khi DEBUG
# -------------------------------

@csrf_exempt
def p24_manual_finalize(request):
    if not settings.DEBUG:
        return JsonResponse({"error": "Not available on production"}, status=404)

    data = _safe_json_or_form(request)
    sid = (data.get("sid") or data.get("sessionId") or "").strip()
    txid = data.get("txid") or data.get("TxID") or data.get("orderId")
    if not sid or not txid:
        return JsonResponse({"error": "sid and txid are required"}, status=400)

    cached = cache.get(f"p24:billing:{sid}") or {}
    amount = int(cached.get("amount") or 0)
    currency = cached.get("currency") or "PLN"
    if amount <= 0:
        return JsonResponse({"error": "Cached amount not found. Start payment again."}, status=400)

    try:
        order_id = int(str(txid).strip())
    except Exception:
        return JsonResponse({"error": "Invalid txid"}, status=400)

    ok, verify_json = _verify_with_p24(sid, order_id, amount, currency)
    if not ok:
        return JsonResponse({"status": "invalid", "verify": verify_json}, status=400)

    try:
        bill, _ = _finalize_bill_after_success(sid, request)
        bill.pz24_order_id = order_id
        bill.save(update_fields=["pz24_order_id"])
        cache.set(f"p24:verified:{sid}", 1, timeout=10 * 60)
    except Exception as e:
        logger.exception("Finalize failed in manual endpoint: %s", e)
        return JsonResponse({"status": "ok_but_finalize_failed", "detail": str(e)}, status=500)

    return JsonResponse({"status": "success"})
