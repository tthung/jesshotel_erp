# dotykacka_view.py
from django.shortcuts import render, redirect
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.http.response import HttpResponseBase
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.utils import timezone
from django.utils.timezone import now
from django.conf import settings
from django.db.models import Q
from decimal import Decimal
from datetime import date, datetime, timedelta, time
from api.models import (DotykackaProduct, 
                        DotykackaCategory, 
                        DotykackaProductIngredient, 
                        DotykackaWarehouse, 
                        DotykackaWarehouseProduct, 
                        FakturowniaWarehouse, 
                        DotykackaTable, 
                        DotykackaBranch, 
                        DotykackaEmployee, 
                        DotykackaOrder,
                        DotykackaOrderItem)
from api.services import is_document_locked
from api.utils.dotykacka_access_token import get_access_token
from accounts.logging_utils import log_event
import requests, csv, re, json, logging

logger = logging.getLogger(__name__)  # Logging để kiểm soát lỗi nội bộ


def normalize_dotykacka_date(date_str, is_start=True):
    """
    Convert 'YYYY-MM-DD' => 'YYYY-MM-DDT00:00:00.000Z' (start)
                       or => 'YYYY-MM-DDT23:59:59.999Z' (end)
    """
    if len(date_str) == 10:
        if is_start:
            return f"{date_str}T00:00:00.000Z"
        else:
            return f"{date_str}T23:59:59.999Z"
    return date_str  # Nếu đã đúng format thì giữ nguyên

### Hàm chuẩn hóa cập nhật dữ liệu (template)
def fetch_and_update_auto(request, data_type, model_class, process_item_func, extra_path=""):
    try:
        start_page = int(request.GET.get("start_page", 1))
        if start_page < 1:
            raise ValueError
    except ValueError:
        return JsonResponse({"message": "Invalid start page number"}, status=400)

    access_token, cloud_id, auth = get_access_token()
    if isinstance(access_token, HttpResponseBase):
        return access_token

    if not access_token:
        logger.error("Access Token is None when call fetch_and_update")
        return JsonResponse({"message": "Cloud ID does not exist!"}, status=400)

    API_URL = f"{settings.DOTYKACKA_API_URL}{cloud_id}/{data_type}{extra_path}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }

    per_page = 200  # Đặt đúng limit của API
    page = start_page
    max_pages = int(request.GET.get("max_pages", 0))
    updated_count = 0
    pages_fetched = 0

    # Request trang đầu để xác định paging info
    params = {"page": page, "limit": per_page}
    response = requests.get(API_URL, headers=headers, params=params)

    # Refresh token nếu hết hạn
    if response.status_code == 403 and "ACCESS_TOKEN_EXPIRED" in response.text:
        access_token, cloud_id, auth = get_access_token(force_refresh=True)
        headers["Authorization"] = f"Bearer {access_token}"
        response = requests.get(API_URL, headers=headers, params=params)

    if response.status_code == 404:
        logger.info(f"Reached last page: API returned 404 at page {page}")
        return JsonResponse({
            "message": f"No data at page {page}"
        })

    if response.status_code != 200:
        return JsonResponse({
            "message": f"Error fetching page {page}",
            "details": response.text
        }, status=400)

    resp_json = response.json()
    data = resp_json.get("data", [])
    last_page = resp_json.get("lastPage")
    next_page = resp_json.get("nextPage")

    # Nếu có lastPage (và là số), dùng kiểu paging Table
    if last_page:
        try:
            last_page_num = int(last_page)
        except Exception:
            last_page_num = None
    else:
        last_page_num = None

    # === Nếu có lastPage: loop theo lastPage (kiểu TABLE) ===
    if last_page_num:
        for page_num in range(page, last_page_num + 1):
            # Nếu không phải page đầu thì request lại
            if page_num != page:
                params = {"page": page_num, "limit": per_page}
                response = requests.get(API_URL, headers=headers, params=params)
                if response.status_code == 403 and "ACCESS_TOKEN_EXPIRED" in response.text:
                    access_token, cloud_id, auth = get_access_token(force_refresh=True)
                    headers["Authorization"] = f"Bearer {access_token}"
                    response = requests.get(API_URL, headers=headers, params=params)
                if response.status_code != 200:
                    return JsonResponse({
                        "message": f"Error fetching page {page_num}",
                        "details": response.text
                    }, status=400)
                resp_json = response.json()
                data = resp_json.get("data", [])

            if not data:
                break

            for item in data:
                process_item_func(item, auth)
                updated_count += 1

            if len(data) < per_page:
                break

            pages_fetched += 1
            if max_pages and pages_fetched >= max_pages:
                break
            # Log để biết tiến trình
            print("Updated page:", page_num)

    # === Nếu không có lastPage: lặp theo data/404/nextPage (kiểu ORDER) ===
    else:
        while True:
            if not data:
                break

            for item in data:
                process_item_func(item, auth)
                updated_count += 1

            pages_fetched += 1
            if max_pages and pages_fetched >= max_pages:
                break

            # Ưu tiên lặp theo nextPage nếu có, fallback sang cộng thủ công
            next_page_val = resp_json.get("nextPage")
            if next_page_val and int(next_page_val) > page:
                page = int(next_page_val)
            else:
                page += 1

            params = {"page": page, "limit": per_page}
            response = requests.get(API_URL, headers=headers, params=params)

            if response.status_code == 403 and "ACCESS_TOKEN_EXPIRED" in response.text:
                access_token, cloud_id, auth = get_access_token(force_refresh=True)
                headers["Authorization"] = f"Bearer {access_token}"
                response = requests.get(API_URL, headers=headers, params=params)

            if response.status_code == 404:
                logger.info(f"Reached last page: API returned 404 at page {page}")
                break
            if response.status_code != 200:
                return JsonResponse({
                    "message": f"Error fetching page {page}",
                    "details": response.text
                }, status=400)

            resp_json = response.json()
            data = resp_json.get("data", [])

            # Log để biết tiến trình
            print("Updated page:", page)

    return JsonResponse({
        "message": f"Total updated: {updated_count}"
    })

def fetch_and_update_by_date(request, data_type, model_class, process_item_func, extra_path=""):
    try:
        start_page = int(request.GET.get("start_page", 1))
        if start_page < 1:
            raise ValueError
    except ValueError:
        return JsonResponse({"message": "Invalid start page number"}, status=400)

    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    
    if not from_date or not to_date:
        from_date = str(now().date())
        to_date = str(now().date())

    from_date = normalize_dotykacka_date(from_date, is_start=True)
    to_date = normalize_dotykacka_date(to_date, is_start=False)

    access_token, cloud_id, auth = get_access_token()
    if isinstance(access_token, HttpResponseBase):
        return access_token

    if not access_token:
        logger.error("Access Token is None when call fetch_and_update_by_date")
        return JsonResponse({"message": "Cloud ID does not exist!"}, status=400)

    API_URL = f"{settings.DOTYKACKA_API_URL}{cloud_id}/{data_type}{extra_path}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }

    per_page = 200
    page = start_page
    updated_count = 0
    pages_fetched = 0

    filter_str = f"created|gteq|{from_date};created|lt|{to_date}"
    
    print("Filter: ", filter_str)

    while True:
        params = {
            "page": page,
            "limit": per_page,
            "filter": filter_str,
        }
        response = requests.get(API_URL, headers=headers, params=params)
        
        print("Response status: ", response.status_code)

        if response.status_code == 403 and "ACCESS_TOKEN_EXPIRED" in response.text:
            access_token, cloud_id, auth = get_access_token(force_refresh=True)
            headers["Authorization"] = f"Bearer {access_token}"
            response = requests.get(API_URL, headers=headers, params=params)

        if response.status_code == 404:
            logger.info(f"Reached last page: API returned 404 at page {page}")
            break

        if response.status_code != 200:
            return JsonResponse({
                "message": f"Error fetching page {page}",
                "details": response.text
            }, status=400)

        resp_json = response.json()
        data = resp_json.get("data", [])
        if not data:
            break

        for item in data:
            process_item_func(item, auth)
            updated_count += 1

        pages_fetched += 1

        if len(data) < per_page:
            break
        page += 1
        print("Page: ", page)

    return JsonResponse({
        "message": f"Total Page: {page}, Total updated: {updated_count}"
    })
    
@login_required
def update_deleted(request, data_type, model_class, process_item_func, extra_path=""):
    try:
        start_page = int(request.GET.get("start_page", 1))
        if start_page < 1:
            raise ValueError
    except ValueError:
        return JsonResponse({"message": "Invalid start page number"}, status=400)

    access_token, cloud_id, auth = get_access_token()
    if isinstance(access_token, HttpResponseBase):
        return access_token

    if not access_token:
        logger.error("Access Token is None when call fetch_and_update_by_date")
        return JsonResponse({"message": "Cloud ID does not exist!"}, status=400)

    API_URL = f"{settings.DOTYKACKA_API_URL}{cloud_id}/{data_type}{extra_path}"
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Accept": "application/json",
    }

    per_page = 200
    page = start_page
    updated_count = 0
    pages_fetched = 0

    filter_str = f"deleted|eq|true"
    
    print("Filter: ", filter_str)

    while True:
        params = {
            "filter": filter_str,
            "page": page,
            "limit": per_page,
        }
        response = requests.get(API_URL, headers=headers, params=params)
        
        print("Params: ", params)
        print("Response URL: ", response.url)

        if response.status_code == 403 and "ACCESS_TOKEN_EXPIRED" in response.text:
            access_token, cloud_id, auth = get_access_token(force_refresh=True)
            headers["Authorization"] = f"Bearer {access_token}"
            response = requests.get(API_URL, headers=headers, params=params)

        if response.status_code == 404:
            logger.info(f"Reached last page: API returned 404 at page {page}")
            break

        if response.status_code != 200:
            return JsonResponse({
                "message": f"Error fetching page {page}",
                "details": response.text
            }, status=400)

        resp_json = response.json()
        data = resp_json.get("data", [])
        if not data:
            break

        for item in data:
            process_item_func(item, auth)
            updated_count += 1

        pages_fetched += 1

        if len(data) < per_page:
            break
        page += 1
        print("Page: ", page)

    return JsonResponse({
        "message": f"Total Page: {page}, Total updated: {updated_count}"
    })

@login_required
def dotykacka_orders_view(request):
    search_query = request.GET.get("search", "").strip()
    page_number  = request.GET.get("page", 1)
    per_page     = 50

    employee_id = request.GET.get("employee_id", "").strip()
    from_date   = request.GET.get("from_date", "").strip()
    to_date     = request.GET.get("to_date", "").strip()

    orders = DotykackaOrder.objects.all()

    # employee
    if employee_id:
        try:
            orders = orders.filter(employee_id=int(employee_id))
        except ValueError:
            pass

    # search
    if search_query:
        q = Q(document_number__icontains=search_query) | Q(id__icontains=search_query)
        if search_query.isdigit():
            q |= Q(id=int(search_query))
        orders = orders.filter(q)

    if from_date and to_date:
        try:
            d1 = datetime.fromisoformat(from_date).date()
            d2 = datetime.fromisoformat(to_date).date()
            if d2 < d1:
                d1, d2 = d2, d1
            tz = timezone.get_current_timezone()
            start_dt_local = datetime.combine(d1, time.min)
            end_dt_local   = datetime.combine(d2 + timedelta(days=1), time.min)  # exclusive
            start_dt = timezone.make_aware(start_dt_local, tz)
            end_dt   = timezone.make_aware(end_dt_local, tz)
            orders = orders.filter(created__gte=start_dt, created__lt=end_dt)
        except Exception:
            pass

    orders = orders.order_by("-created")

    employees = DotykackaEmployee.objects.filter(deleted=False, enabled=True).order_by("name")

    paginator = Paginator(orders, per_page)
    page_obj  = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_orders.html", {
        "orders": page_obj,
        "employees": employees,
        "employee_id": employee_id,
        "search_query": search_query,
        "from_date": from_date,
        "to_date": to_date,
        "parent": "pages",
        "segment": "dotykacka_orders",
    })

@login_required
def dotykacka_order_detail_view(request, pk: int):
    order = DotykackaOrder.objects.filter(id=pk).first()
    if not order:
        messages.error(request, "Order not found.")
        return redirect("api:dotykacka_orders_view")
    items = DotykackaOrderItem.objects.filter(order_id=order.id).order_by("id")
    employee = DotykackaEmployee.objects.filter(employee_id=order.employee_id).first()
    return render(request, "api/dotykacka/dotykacka_order_detail.html", {
        "order": order,
        "items": items,
        "employee": employee,
        "parent": "pages",
        "segment": "dotykacka_order_detail",
    })


@login_required
def dotykacka_orders_export_csv(request):
    search_query = request.GET.get("search", "").strip()
    employee_id = request.GET.get("employee_id", "").strip()
    from_date = request.GET.get("from_date", "").strip()
    to_date = request.GET.get("to_date", "").strip()

    qs = DotykackaOrder.objects.all()

    if employee_id:
        try: qs = qs.filter(employee_id=int(employee_id))
        except ValueError: pass

    if search_query:
        q = Q(document_number__icontains=search_query) | Q(id__icontains=search_query)
        if search_query.isdigit(): q |= Q(id=int(search_query))
        qs = qs.filter(q)

    if from_date and to_date:
        try:
            d1 = datetime.fromisoformat(from_date).date()
            d2 = datetime.fromisoformat(to_date).date()
            if d2 < d1: d1, d2 = d2, d1
            tz = timezone.get_current_timezone()
            start_dt = timezone.make_aware(datetime.combine(d1, time.min), tz)
            end_dt   = timezone.make_aware(datetime.combine(d2 + timedelta(days=1), time.min), tz)
            qs = qs.filter(created__gte=start_dt, created__lt=end_dt)
        except Exception:
            pass

    qs = qs.order_by("created")

    resp = HttpResponse(content_type="text/csv")
    resp['Content-Disposition'] = 'attachment; filename="orders_export.csv"'
    w = csv.writer(resp)
    w.writerow([
        "order_id","document_number","created","status","employee_id","branch_id",
        "paid","currency","total_value_rounded",
        "order_item_id","product_id","name","quantity","unit",
        "unit_price_with_vat","total_price_with_vat"
    ])

    for o in qs:
        items = list(DotykackaOrderItem.objects.filter(order_id=o.id).order_by("id"))
        if not items:
            w.writerow([o.id,o.document_number,o.created,o.status,o.employee_id,o.branch_id,
                        o.paid,o.currency,o.total_value_rounded,
                        "","","","","","",""])
        else:
            for it in items:
                w.writerow([o.id,o.document_number,o.created,o.status,o.employee_id,o.branch_id,
                            o.paid,o.currency,o.total_value_rounded,
                            it.id,it.product_id,it.name,it.quantity,it.unit,
                            it.unit_price_with_vat,it.total_price_with_vat])
    return resp
    
def process_orders(item, auth):
    DotykackaOrder.objects.update_or_create(
        id=item["id"],
        defaults={
            "cloud_id": item["_cloudId"],
            "branch_id": item["_branchId"],
            "seller_id": item["_sellerId"],
            "course_id": item["_courseId"],
            "customer_id": item["_customerId"],
            "eet_subject_id": item["_eetSubjectId"],
            "employee_id": item["_employeeId"],
            "related_invoice_id": item["_relatedInvoiceId"],
            "related_order_id": item["_relatedOrderId"],
            "source_order_id": item["_sourceOrderId"],
            "table_id": item["_tableId"],
            "bkp": item["bkp"],
            "canceled_date": item["canceledDate"],
            "completed": item["completed"],
            "created": item["created"],
            "currency": item["currency"],
            "document_number": item["documentNumber"],
            "document_type": item["documentType"],
            "external_id": item["externalId"],
            "fik": item["fik"],
            "flags": item["flags"],
            "item_count": item["itemCount"],
            "location_accuracy": item["locationAccuracy"],
            "location_date": item["locationDate"],
            "location_latitude": item["locationLatitude"],
            "location_longitude": item["locationLongitude"],
            "merchant_print_data": item["merchantPrintData"],
            "note": item["note"],
            "paid": item["paid"],
            "parked": item["parked"],
            "pkp": item["pkp"],
            "points": item["points"],
            "print_data": item["printData"],
            "status": item["status"],
            "tags": item["tags"],
            "tip_amount": item["tipAmount"],
            "total_value_rounded": item["totalValueRounded"],
            "updated": item["updated"],
            "version_date": item["versionDate"],
        }
    )

@login_required
@csrf_exempt
def update_dotykacka_orders_by_date(request):
    return fetch_and_update_by_date(request, "orders", DotykackaOrder, process_orders)

@login_required
def dotykacka_order_items_view(request):
    """Hiển thị danh sách order từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang
    
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")

    today = date.today()

    if not from_date or not to_date:
        from_date = today.isoformat()
        to_date = today.isoformat()

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        queries = Q(id__icontains=search_query)
        if search_query.isdigit():
            queries = queries | Q(id=int(search_query))
        order_item = DotykackaOrderItem.objects.filter(queries)
    else:
        order_item = DotykackaOrderItem.objects.all()

    # Add default ordering
    order_items = order_item.order_by('-created')

    # Phân trang
    paginator = Paginator(order_items, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_order_items.html", {
        "order_items": page_obj,
        "search_query": search_query,
        "from_date": from_date,
        "to_date": to_date,
        "parent": "pages",
        "segment": "dotykacka_order_items",
    })
    
def process_order_items(item, auth):
    DotykackaOrderItem.objects.update_or_create(
        id=item["id"],
        defaults={
            "cloud_id": item["_cloudId"],
            "branch_id": item["_branchId"],
            "category_id": item["_categoryId"],
            "course_id": item["_courseId"],
            "customer_id": item["_customerId"],
            "eet_subject_id": item["_eetSubjectId"],
            "employee_id": item["_employeeId"],
            "order_id": item["_orderId"],
            "product_id": item["_productId"],
            "related_order_item_id": item["_relatedOrderItemId"],
            "seller_id": item["_sellerId"],
            "alternative_name": item["alternativeName"],
            "billed_unit_price_with_vat": item["billedUnitPriceWithVat"],
            "billed_unit_price_without_vat": item["billedUnitPriceWithoutVat"],
            "canceled_date": item["canceledDate"],
            "completed": item["completed"],
            "created": item["created"],
            "currency": item["currency"],
            "discount_percent": item["discountPercent"],
            "discount_permitted": item["discountPermitted"],
            "ean": item["ean"],
            "flags": item["flags"],
            "name": item["name"],
            "note": item["note"],
            "on_sale": item["onSale"],
            "packaging": item["packaging"],
            "parked": item["parked"],
            "points": item["points"],
            "preparation_duration": item["preparationDuration"],
            "quantity": item["quantity"],
            "stock_deduct": item["stockDeduct"],
            "subtitle": item["subtitle"],
            "tags": item["tags"],
            "total_price_with_vat": item["totalPriceWithVat"],
            "total_price_without_vat": item["totalPriceWithoutVat"],
            "unit": item["unit"],
            "unit_price_with_vat": item["unitPriceWithVat"],
            "unit_price_without_vat": item["unitPriceWithoutVat"],
            "unit_purchase_price": item["unitPurchasePrice"],
            "updated": item["updated"],
            "version_date": item["versionDate"],
            "order_item_customizations": item["orderItemCustomizations"],
        }
    )

@login_required
@csrf_exempt
def update_dotykacka_order_items_by_date(request):
    return fetch_and_update_by_date(request, "order-items", DotykackaOrderItem, process_order_items)

@login_required
def dotykacka_employees_view(request):
    """Hiển thị danh sách employee từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries | Q(employee_id=int(search_query))
        employees = DotykackaEmployee.objects.filter(queries)
    else:
        employees = DotykackaEmployee.objects.all()

    # Add default ordering
    employees = employees.order_by('employee_id')

    # Phân trang
    paginator = Paginator(employees, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_employees.html", {
        "employees": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "dotykacka_employees",
    })
    
def process_employee(item, auth):
    DotykackaEmployee.objects.update_or_create(
        employee_id=item["id"],
        defaults={
            "cloud_id": item["_cloudId"],
            "seller_id": item["_sellerId"],
            "access_level": item["accessLevel"],
            "barcode": item["barcode"],
            "deleted": item["deleted"],
            "email": item["email"],
            "enabled": item["enabled"],
            "hex_color": item["hexColor"],
            "max_discount": item["maxDiscount"],
            "modified_by": item["modifiedBy"],
            "name": item["name"],
            "phone": item["phone"],
            "require_pin_always": item["requirePinAlways"],
            "stock_access_level": item["stockAccessLevel"],
            "tags": item["tags"],
            "version_date": item["versionDate"],
        }
    )

@login_required
@csrf_exempt
def update_employees(request):
    # 1) Update thường
    resp_normal = fetch_and_update_auto(request, "employees", DotykackaEmployee, process_employee)
    # 2) Update deleted
    resp_deleted = update_deleted(request, "employees", DotykackaEmployee, process_employee)

    def _extract_int(pattern, text, default=0):
        m = re.search(pattern, text or "")
        return int(m.group(1)) if m else default

    try:
        data_normal = json.loads(resp_normal.content.decode("utf-8"))
    except Exception:
        data_normal = {"message": ""}

    try:
        data_deleted = json.loads(resp_deleted.content.decode("utf-8"))
    except Exception:
        data_deleted = {"message": ""}

    total_normal = _extract_int(r"Total updated:\s*(\d+)", data_normal.get("message"))
    total_deleted = _extract_int(r"Total updated:\s*(\d+)", data_deleted.get("message"))
    total_pages_deleted = _extract_int(r"Total Page:\s*(\d+)", data_deleted.get("message"))

    return JsonResponse({
        "message": "Employees updated (normal + deleted)",
        "normal": {
            "raw": data_normal.get("message"),
            "updated": total_normal,
        },
        "deleted": {
            "raw": data_deleted.get("message"),
            "pages": total_pages_deleted,
            "updated": total_deleted,
        },
        "total_updated": total_normal + total_deleted,
    })
    
@login_required
def dotykacka_branches_view(request):
    """Hiển thị danh sách branch từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(branch_id=int(search_query))
        branches = DotykackaBranch.objects.filter(queries)
    else:
        branches = DotykackaBranch.objects.all()

    # Add default ordering
    branches = branches.order_by('branch_id')

    # Phân trang
    paginator = Paginator(branches, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_branches.html", {
        "branches": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "dotykacka_branches",
    })

def process_branches(item, auth):
    DotykackaBranch.objects.update_or_create(
        branch_id=item["id"],
        defaults={
            "cloud_id": item["_cloudId"],
            "created": item["created"],
            "deleted": item["deleted"],
            "display": item["display"],
            "features": item["features"],
            "flags": item["flags"],
            "name": item["name"],
            "version_date": item["versionDate"],
        }
    )

@login_required
@csrf_exempt
def update_branches(request):
    # 1) Update thường
    resp_normal = fetch_and_update_auto(request, "branches", DotykackaBranch, process_branches)
    # 2) Update deleted
    resp_deleted = update_deleted(request, "branches", DotykackaBranch, process_branches)

    def _extract_int(pattern, text, default=0):
        m = re.search(pattern, text or "")
        return int(m.group(1)) if m else default

    try:
        data_normal = json.loads(resp_normal.content.decode("utf-8"))
    except Exception:
        data_normal = {"message": ""}

    try:
        data_deleted = json.loads(resp_deleted.content.decode("utf-8"))
    except Exception:
        data_deleted = {"message": ""}

    total_normal = _extract_int(r"Total updated:\s*(\d+)", data_normal.get("message"))
    total_deleted = _extract_int(r"Total updated:\s*(\d+)", data_deleted.get("message"))
    total_pages_deleted = _extract_int(r"Total Page:\s*(\d+)", data_deleted.get("message"))

    return JsonResponse({
        "message": "Branches updated (normal + deleted)",
        "normal": {
            "raw": data_normal.get("message"),
            "updated": total_normal,
        },
        "deleted": {
            "raw": data_deleted.get("message"),
            "pages": total_pages_deleted,
            "updated": total_deleted,
        },
        "total_updated": total_normal + total_deleted,
    })

@login_required
def dotykacka_tables_view(request):
    """Hiển thị danh sách branch từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(id=int(search_query))
        tables = DotykackaTable.objects.filter(queries)
    else:
        tables = DotykackaTable.objects.all()

    # Add default ordering
    tables = tables.order_by('-display', 'branch_id', 'location_name', 'name', 'id')

    # Phân trang
    paginator = Paginator(tables, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_tables.html", {
        "tables": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "dotykacka_tables",
    })

def process_tables(item, auth):
    DotykackaTable.objects.update_or_create(
        id=item["id"],
        defaults={
            "name": item["name"],
            "branch_id": item["_branchId"],
            "cloud_id": item["_cloudId"],
            "seller_id": item["_sellerId"],
            "table_group_id": item["_tableGroupId"],
            "display": item["display"],
            "enabled": item["enabled"],
            "location_name": item["locationName"],
            "position_x": item["positionX"],
            "position_y": item["positionY"],
            "rotation": item["rotation"],
            "seats": item["seats"],
            "tags": item["tags"],
            "type": item["type"],
            "version_date": item["versionDate"],
        }
    )

@login_required
@csrf_exempt
def update_tables(request):
    # 1) Update thường
    resp_normal = fetch_and_update_auto(request, "tables", DotykackaTable, process_tables)
    # 2) Update deleted
    resp_deleted = update_deleted(request, "tables", DotykackaTable, process_tables)

    def _extract_int(pattern, text, default=0):
        m = re.search(pattern, text or "")
        return int(m.group(1)) if m else default

    try:
        data_normal = json.loads(resp_normal.content.decode("utf-8"))
    except Exception:
        data_normal = {"message": ""}

    try:
        data_deleted = json.loads(resp_deleted.content.decode("utf-8"))
    except Exception:
        data_deleted = {"message": ""}

    total_normal = _extract_int(r"Total updated:\s*(\d+)", data_normal.get("message"))
    total_deleted = _extract_int(r"Total updated:\s*(\d+)", data_deleted.get("message"))
    total_pages_deleted = _extract_int(r"Total Page:\s*(\d+)", data_deleted.get("message"))

    return JsonResponse({
        "message": "Tables updated (normal + deleted)",
        "normal": {
            "raw": data_normal.get("message"),
            "updated": total_normal,
        },
        "deleted": {
            "raw": data_deleted.get("message"),
            "pages": total_pages_deleted,
            "updated": total_deleted,
        },
        "total_updated": total_normal + total_deleted,
    })

@login_required
def dotykacka_products_view(request):
    """Hiển thị danh sách sản phẩm từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        queries = Q(name__icontains=search_query) 
        try:
            queries |= Q(ean__contains=[search_query])  # nếu ean là list
        except:
            pass
        if search_query.isdigit():
            queries |= Q(product_id=int(search_query))

        products = DotykackaProduct.objects.filter(queries)
    else:
        products = DotykackaProduct.objects.all()

    # Add default ordering
    products = products.order_by('product_id')

    # Phân trang
    paginator = Paginator(products, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_products.html", {
        "products": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "dotykacka_products",
    })
    
def process_product_item(item, auth):
    """Xử lý và lưu Product từ dữ liệu API"""

    category_id = item.get("_categoryId")
    cloud_id = item.get("_cloudId")

    if not category_id:
        category, _ = DotykackaCategory.objects.get_or_create(
            category_id=999999999,
            defaults={
                "cloud_id": cloud_id,
                "name": "Uncategorized",
                "display": True,
                "deleted": False,
                "hex_color": "#CCCCCC",
                "sort_order": 999999,
                "version_date": item.get("versionDate"),
            }
        )
    else:
        category, _ = DotykackaCategory.objects.get_or_create(
            category_id=category_id,
            defaults={
                "cloud_id": cloud_id,
                "name": "Unknown Category",
                "display": True,
                "deleted": False,
                "hex_color": "#FFFFFF",
                "sort_order": 0,
                "version_date": item.get("versionDate"),
            }
        )

    DotykackaProduct.objects.update_or_create(
        product_id=item["id"],
        defaults={
            "category": category,
            "cloud_id": item["_cloudId"],
            "default_course_id": item.get("_defaultCourseId"),
            "eet_subject_id": item.get("_eetSubjectId"),
            "supplier_id": item.get("_supplierId"),
            "allergens": item.get("allergens", []),
            "alternative_name": item.get("alternativeName"),
            "created": item.get("created"),
            "currency": item.get("currency"),
            "deleted": item.get("deleted", False),
            "delivery_note_ids": item.get("deliveryNoteIds", []),
            "description": item.get("description"),
            "discount_percent": item.get("discountPercent", Decimal("0.00")),
            "discount_permitted": item.get("discountPermitted", False),
            "display": item.get("display", True),
            "ean": item.get("ean", []),
            "external_id": item.get("externalId"),
            "features": item.get("features", []),
            "flags": item.get("flags", 0),
            "hex_color": item.get("hexColor"),
            "margin": item.get("margin"),
            "margin_min": item.get("marginMin"),
            "modified_by": item.get("modifiedBy"),
            "name": item.get("name"),
            "image_url": item.get('imageUrl'),
            "notes": item.get("notes", []),
            "on_sale": item.get("onSale", False),
            "package_item": item.get("packageItem"),
            "packaging": item.get("packaging"),
            "packaging_measurement": item.get("packagingMeasurement"),
            "packaging_price_with_vat": item.get("packagingPriceWithVat"),
            "plu": item.get("plu", []),
            "price_in_points": item.get("priceInPoints"),
            "price_with_vat": item.get("priceWithVat"),
            "price_with_vatB": item.get("priceWithVatB"),
            "price_with_vatC": item.get("priceWithVatC"),
            "price_with_vatD": item.get("priceWithVatD"),
            "price_with_vatE": item.get("priceWithVatE"),
            "price_without_vat": item.get("priceWithoutVat"),
            "purchase_price_without_vat": item.get("purchasePriceWithoutVat"),
            "requires_price_entry": item.get("requiresPriceEntry", False),
            "sort_order": item.get("sortOrder"),
            "stock_deduct": item.get("stockDeduct", True),
            "stock_overdraft": item.get("stockOverdraft"),
            "subtitle": item.get("subtitle"),
            "supplier_product_code": item.get("supplierProductCode"),
            "tags": item.get("tags", []),
            "translated_description": item.get("translatedDescription", {}),
            "translated_name": item.get("translatedName", {}),
            "unit": item.get("unit"),
            "unit_measurement": item.get("unitMeasurement"),
            "vat": item.get("vat"),
            "version_date": item.get("versionDate"),
            "preparation_duration": item.get("preparationDuration"),
            "points": item.get("points"),
        }
    )
    
@login_required
@csrf_exempt
def update_products(request):
    # 1) Update thường
    resp_normal = fetch_and_update_auto(request, "products", DotykackaProduct, process_product_item)
    # 2) Update deleted
    resp_deleted = update_deleted(request, "products", DotykackaProduct, process_product_item)

    def _extract_int(pattern, text, default=0):
        m = re.search(pattern, text or "")
        return int(m.group(1)) if m else default

    try:
        data_normal = json.loads(resp_normal.content.decode("utf-8"))
    except Exception:
        data_normal = {"message": ""}

    try:
        data_deleted = json.loads(resp_deleted.content.decode("utf-8"))
    except Exception:
        data_deleted = {"message": ""}

    total_normal = _extract_int(r"Total updated:\s*(\d+)", data_normal.get("message"))
    total_deleted = _extract_int(r"Total updated:\s*(\d+)", data_deleted.get("message"))
    total_pages_deleted = _extract_int(r"Total Page:\s*(\d+)", data_deleted.get("message"))

    return JsonResponse({
        "message": "Products updated (normal + deleted)",
        "normal": {
            "raw": data_normal.get("message"),
            "updated": total_normal,
        },
        "deleted": {
            "raw": data_deleted.get("message"),
            "pages": total_pages_deleted,
            "updated": total_deleted,
        },
        "total_updated": total_normal + total_deleted,
    })

@login_required
def dotykacka_categories_view(request):
    """Hiển thị danh sách danh mục từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(category_id=int(search_query))
        categories = DotykackaCategory.objects.filter(queries)
    else:
        categories = DotykackaCategory.objects.all()

    # Add default ordering
    categories = categories.order_by('name')

    # Phân trang
    paginator = Paginator(categories, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_categories.html", {
        "categories": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "dotykacka_categories",
    })

### Ví dụ cho Categories
def process_category_item(item, auth):
    DotykackaCategory.objects.update_or_create(
        category_id=item["id"],
        defaults={
            "cloud_id": item["_cloudId"],
            "default_course_id": item["_defaultCourseId"],
            "eet_subject_id": item["_eetSubjectId"],
            "deleted": item["deleted"],
            "display": item["display"],
            "external_id": item["externalId"],
            "flags": item["flags"],
            "hex_color": item["hexColor"],
            "margin": item["margin"],
            "max_discount": item["maxDiscount"],
            "modified_by": item["modifiedBy"],
            "name": item["name"],
            "sort_order": item["sortOrder"],
            "tags": item["tags"],
            "translated_name": item["translatedName"],
            "vat": item["vat"],
            "version_date": item["versionDate"],
        }
    )

@login_required
@csrf_exempt
def update_categories(request):
    # 1) Update thường
    resp_normal = fetch_and_update_auto(request, "categories", DotykackaCategory, process_category_item)
    # 2) Update deleted
    resp_deleted = update_deleted(request, "categories", DotykackaCategory, process_category_item)

    def _extract_int(pattern, text, default=0):
        m = re.search(pattern, text or "")
        return int(m.group(1)) if m else default

    try:
        data_normal = json.loads(resp_normal.content.decode("utf-8"))
    except Exception:
        data_normal = {"message": ""}

    try:
        data_deleted = json.loads(resp_deleted.content.decode("utf-8"))
    except Exception:
        data_deleted = {"message": ""}

    total_normal = _extract_int(r"Total updated:\s*(\d+)", data_normal.get("message"))
    total_deleted = _extract_int(r"Total updated:\s*(\d+)", data_deleted.get("message"))
    total_pages_deleted = _extract_int(r"Total Page:\s*(\d+)", data_deleted.get("message"))

    return JsonResponse({
        "message": "Categories updated (normal + deleted)",
        "normal": {
            "raw": data_normal.get("message"),
            "updated": total_normal,
        },
        "deleted": {
            "raw": data_deleted.get("message"),
            "pages": total_pages_deleted,
            "updated": total_deleted,
        },
        "total_updated": total_normal + total_deleted,
    })

@login_required
def dotykacka_product_ingredients_view(request):
    """Hiển thị danh sách sản phẩm từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(product_ingredient_id=int(search_query))
        products_ingredients = DotykackaProductIngredient.objects.filter(queries)
    else:
        products_ingredients = DotykackaProductIngredient.objects.all()

    # Add default ordering
    products_ingredients = products_ingredients.order_by('product_id')

    # Phân trang
    paginator = Paginator(products_ingredients, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_product_ingredients.html", {
        "products_ingredients": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "dotykacka_product_ingredients",
    })
    
def process_product_ingredient_item(item, auth):
    parent_product_instance, _ = DotykackaProduct.objects.get_or_create(
        product_id=item["_parentProductId"],
        defaults={"cloud_id": item["_cloudId"]}
    )
    product_instance, _ = DotykackaProduct.objects.get_or_create(
        product_id=item["_productId"],
        defaults={"cloud_id": item["_cloudId"]}
    )

    DotykackaProductIngredient.objects.update_or_create(
        cloud_id=item["_cloudId"],
        parent_product=parent_product_instance,
        product=product_instance,
        defaults={
            "product_ingredient_id": item["id"],
            "deleted": item["deleted"],
            "quantity": item["quantity"],
            "unit": item["unit"],
            "version_date": item["versionDate"],
        }
    )
    
@login_required
@csrf_exempt
def update_products_ingredients(request):
    # 1) Update thường
    resp_normal = fetch_and_update_auto(request, "product-ingredients", DotykackaProductIngredient, process_product_ingredient_item)
    # 2) Update deleted
    resp_deleted = update_deleted(request, "product-ingredients", DotykackaProductIngredient, process_product_ingredient_item)

    def _extract_int(pattern, text, default=0):
        m = re.search(pattern, text or "")
        return int(m.group(1)) if m else default

    try:
        data_normal = json.loads(resp_normal.content.decode("utf-8"))
    except Exception:
        data_normal = {"message": ""}

    try:
        data_deleted = json.loads(resp_deleted.content.decode("utf-8"))
    except Exception:
        data_deleted = {"message": ""}

    total_normal = _extract_int(r"Total updated:\s*(\d+)", data_normal.get("message"))
    total_deleted = _extract_int(r"Total updated:\s*(\d+)", data_deleted.get("message"))
    total_pages_deleted = _extract_int(r"Total Page:\s*(\d+)", data_deleted.get("message"))

    return JsonResponse({
        "message": "Products ingredients updated (normal + deleted)",
        "normal": {
            "raw": data_normal.get("message"),
            "updated": total_normal,
        },
        "deleted": {
            "raw": data_deleted.get("message"),
            "pages": total_pages_deleted,
            "updated": total_deleted,
        },
        "total_updated": total_normal + total_deleted,
    })

@login_required
def dotykacka_warehouses_view(request):
    """Hiển thị danh sách kho từ Dotykacka"""
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang
    
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(warehouse_id=int(search_query))
        warehouses = DotykackaWarehouse.objects.filter(queries)
    else:
        warehouses = DotykackaWarehouse.objects.all()

    # Add default ordering
    warehouses = warehouses.order_by('warehouse_id')
    
    fakturownia_warehouses = FakturowniaWarehouse.objects.all()
    fakturownia_warehouse_choices = [(fw.id, fw.name) for fw in fakturownia_warehouses]

    # Phân trang
    paginator = Paginator(warehouses, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_warehouses.html", {
        "warehouses": page_obj,
        "fakturownia_warehouse_choices": fakturownia_warehouse_choices,
        "search_query": search_query,
        "parent": "pages",
        "segment": "dotykacka_warehouses",
    })
    
def process_warehouse_item(item, auth):
    DotykackaWarehouse.objects.update_or_create(
        warehouse_id=item["id"],
        defaults={
            "cloud_id": item["_cloudId"],
            "barcode": item["barcode"],
            "deleted": item["deleted"],
            "enabled": item["enabled"],
            "hex_color": item["hexColor"],
            "name": item["name"],
            "version_date": item["versionDate"],
        }
    )
    
@login_required
@csrf_exempt
def update_warehouses(request):
    # 1) Update thường
    resp_normal = fetch_and_update_auto(request, "warehouses", DotykackaWarehouse, process_warehouse_item)
    # 2) Update deleted
    resp_deleted = update_deleted(request, "warehouses", DotykackaWarehouse, process_warehouse_item)

    def _extract_int(pattern, text, default=0):
        m = re.search(pattern, text or "")
        return int(m.group(1)) if m else default

    try:
        data_normal = json.loads(resp_normal.content.decode("utf-8"))
    except Exception:
        data_normal = {"message": ""}

    try:
        data_deleted = json.loads(resp_deleted.content.decode("utf-8"))
    except Exception:
        data_deleted = {"message": ""}

    total_normal = _extract_int(r"Total updated:\s*(\d+)", data_normal.get("message"))
    total_deleted = _extract_int(r"Total updated:\s*(\d+)", data_deleted.get("message"))
    total_pages_deleted = _extract_int(r"Total Page:\s*(\d+)", data_deleted.get("message"))

    return JsonResponse({
        "message": "Warehouses updated (normal + deleted)",
        "normal": {
            "raw": data_normal.get("message"),
            "updated": total_normal,
        },
        "deleted": {
            "raw": data_deleted.get("message"),
            "pages": total_pages_deleted,
            "updated": total_deleted,
        },
        "total_updated": total_normal + total_deleted,
    })
    
@login_required
@csrf_exempt
def edit_warehouse_dotykacka(request):
    if request.method == "POST":
        warehouse_id = request.POST.get("warehouse_id")
        name = request.POST.get("name")
        barcode = request.POST.get("barcode")
        enabled = request.POST.get("enabled") == "on"
        fakturownia_warehouse_id = request.POST.get("fakturownia_warehouse")

        try:
            warehouse = DotykackaWarehouse.objects.get(warehouse_id=warehouse_id)
            warehouse.name = name
            warehouse.barcode = barcode
            warehouse.enabled = enabled
            warehouse.fakturownia_warehouse = FakturowniaWarehouse.objects.get(id=fakturownia_warehouse_id) if fakturownia_warehouse_id else None
            warehouse.save()

            log_event(request.user, 'Edit Warehouse', warehouse, request=request)
            messages.success(request, 'Warehouse updated successfully!')
        except DotykackaWarehouse.DoesNotExist:
            messages.error(request, 'Warehouse not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('api:dotykacka_warehouses_view')

@login_required
def dotykacka_warehouse_products_view(request):
    """Hiển thị danh sách sản phẩm trong kho từ Dotykacka"""
    warehouse_id = request.GET.get("warehouse_id")
    warehouses_list = DotykackaWarehouse.objects.filter(deleted=False, enabled=True)

    search_query = request.GET.get("search", "").strip()
    page_number = request.GET.get("page", 1)
    per_page = 50

    # Query theo warehouse được chọn
    if search_query:
        queries = Q(product_id__name__icontains=search_query) | Q(warehouse_id__name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(product_id=int(search_query))
        warehouses_products = DotykackaWarehouseProduct.objects.filter(queries)
    else:
        if warehouse_id:
            warehouses_products = DotykackaWarehouseProduct.objects.filter(warehouse_id=warehouse_id)
        else:
            warehouses_products = DotykackaWarehouseProduct.objects.all()

    warehouses_products = warehouses_products.order_by('product_id')

    paginator = Paginator(warehouses_products, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/dotykacka/dotykacka_warehouse_products.html", {
        "warehouses_products": page_obj,
        "search_query": search_query,
        "warehouse_id": warehouse_id,  # Để giữ trạng thái dropdown
        "warehouses_list": warehouses_list,
        "parent": "pages",
        "segment": "dotykacka_warehouse_products",
    })
    
def process_warehouse_product_item(item, auth):
    product_instance, _ = DotykackaProduct.objects.get_or_create(
        product_id=item["id"], defaults={"cloud_id": auth.cloud_id}
    )

    DotykackaWarehouseProduct.objects.update_or_create(
        cloud_id=auth.cloud_id,
        warehouse_id=item["_warehouseId"],
        product=product_instance,
        defaults={
            "purchase_price_without_vat": item.get("purchasePriceWithoutVat"),
            "stock_quantity_status": Decimal(item.get("stockQuantityStatus") or 0),
            "stock_status_version_date": item.get("stockStatusVersionDate"),
        }
    )

@login_required
@csrf_exempt
def update_warehouse_products(request):
    warehouse_id = request.GET.get("warehouse_id")
    if not warehouse_id:
        return JsonResponse({"message": "Missing Warehouse ID"}, status=400)

    access_token, cloud_id, _ = get_access_token()
    sync_warehouse_products(cloud_id, warehouse_id, access_token)
    return JsonResponse({"message": f"Updated warehouse {warehouse_id} successfully!"})

def sync_warehouse_products(cloud_id, warehouse_id, access_token, start_page=1):
    per_page = 20
    page = start_page
    while True:
        url = f"{settings.DOTYKACKA_API_URL}{cloud_id}/warehouses/{warehouse_id}/products/"
        headers = {
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        }
        params = {"page": page, "limit": per_page}

        response = requests.get(url, headers=headers, params=params)

        # Nếu gặp lỗi hết token thì refresh lại
        if response.status_code == 403 and "ACCESS_TOKEN_EXPIRED" in response.text:
            access_token, cloud_id, _ = get_access_token(force_refresh=True)
            headers["Authorization"] = f"Bearer {access_token}"
            response = requests.get(url, headers=headers, params=params)

        if response.status_code == 404:
            logger.info(f"Reached last page: API returned 404 at page {page}")
            break

        if response.status_code != 200:
            logger.warning(f"API Error {response.status_code} at page {page}: {response.text}")
            break  # hoặc continue, tùy nhu cầu, nhưng thường nên dừng lại nếu lỗi khác 200/404

        data = response.json().get("data", [])
        if not data:
            break

        for item in data:
            product_instance, _ = DotykackaProduct.objects.get_or_create(
                product_id=item["id"], defaults={"cloud_id": cloud_id}
            )
            DotykackaWarehouseProduct.objects.update_or_create(
                cloud_id=cloud_id,
                warehouse_id=warehouse_id,
                product=product_instance,
                defaults={
                    "purchase_price_without_vat": item.get("purchasePriceWithoutVat"),
                    "stock_quantity_status": Decimal(item.get("stockQuantityStatus") or 0),
                    "stock_status_version_date": item.get("stockStatusVersionDate"),
                }
            )
        page += 1
        print("Updated page:", page)

def post_stockups_for_document(doc, selections, doty_wh, user_display="system"):    
    access_token, cloud_id, _ = get_access_token()
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }

    items = []
    for sel in selections:
        act = sel.action
        qty = sel.quantity or Decimal("0")
        if qty <= 0 or not sel.dotykacka_product_id:
            continue

        unit_net = sel.unit_price_net_doty or Decimal("0")
        if unit_net <= 0:
            fx_qty = act.quantity or Decimal("0")
            pkg = (qty / fx_qty) if (fx_qty and fx_qty != 0) else Decimal("0")
            pnet_pkg = act.price_net or Decimal("0")
            unit_net = (pnet_pkg / pkg).quantize(DEC4, rounding=ROUND_HALF_UP) if pkg > 0 else Decimal("0")

        item = {
            "_productId": int(sel.dotykacka_product.product_id),
            "quantity": float(qty),                # QTY DOTY
            "purchasePrice": float(unit_net),      # PRICE NET DOTY
        }
        items.append(item)

    if not items:
        return False, {"error": "No valid lines to stockup (quantity <= 0 or product not selected)."}

    try:
        sample = selections[:5]
        pairs = []
        for s in sample:
            g = s.unit_price_gross_doty or Decimal("0")
            if s.dotykacka_product_id and g > 0:
                pairs.append(f"{s.dotykacka_product_id}:{g}")
    except Exception:
        pass

    payload = {
        "currency": getattr(doc, "currency", None) or "PLN",
        "invoiceNumber": doc.number or str(doc.id),
        "note": ((doc.description or f"Sync from Fakturownia doc {doc.id} by {user_display}"))[:240],
        "updatePurchasePrice": True,
        "items": items,
    }

    url = f"{settings.DOTYKACKA_API_URL}{cloud_id}/warehouses/{doty_wh.warehouse_id}/stockups"
    resp = requests.post(url, json=payload, headers=headers)

    if resp.status_code == 403 and "ACCESS_TOKEN_EXPIRED" in resp.text:
        access_token, cloud_id, _ = get_access_token(force_refresh=True)
        headers["Authorization"] = f"Bearer {access_token}"
        resp = requests.post(url, json=payload, headers=headers)

    if resp.status_code in (200, 201):
        try:
            return True, resp.json()
        except Exception:
            return True, {"message": "Stockups OK"}
    return False, {"status": resp.status_code, "body": resp.text}