# fakturownia_view.py
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect, get_object_or_404
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.db.models import Q, Sum
from django.db import transaction
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from api.models import (FakturowniaProduct, 
                        FakturowniaWarehouse, 
                        FakturowniaWarehouseDocument, 
                        FakturowniaWarehouseAction, 
                        FakturowniaInvoice, 
                        FakturowniaClient, 
                        FakturowniaInvoicePosition, 
                        FakturowniaDepartment, 
                        FakturowniaInvoiceInformation,
                        ProductLink,
                        DocumentLineSelection,
                        DotykackaProduct,
                        ProductAlias)
from api.utils.fakturownia_logic_fetch import (do_fetch_fakturownia_clients, 
                                               do_fetch_fakturownia_invoices, 
                                               do_fetch_fakturownia_products, 
                                               do_fetch_fakturownia_warehouse, 
                                               do_fetch_fakturownia_warehouse_documents, 
                                               do_fetch_all_fakturownia_warehouse_actions, 
                                               do_fetch_fakturownia_doc_and_actions_by_id,
                                               do_fetch_fakturownia_invoice_positions, 
                                               do_fetch_fakturownia_departments)
from api.views import post_stockups_for_document
from api.services import resolve_doty_warehouse_from_faktu, is_document_locked, make_fingerprint, get_doty_index
import logging
import csv
import json

logger = logging.getLogger(__name__)

@login_required
def search_client_suggestions(request):
    query = request.GET.get("q", "").strip()
    suggestions = []

    if query:
        clients = FakturowniaClient.objects.filter(
            Q(id__icontains=query) | Q(name__icontains=query)
        ).values("id", "name")[:20]

        for item in clients:
            suggestions.append({
                "id": item["id"],
                "text": f'{item["id"]} - {item["name"]}'
            })

    return JsonResponse({"results": suggestions})

@login_required
def search_department_suggestions(request):
    query = request.GET.get("q", "").strip()
    suggestions = []

    if query:
        departments = FakturowniaDepartment.objects.filter(
            Q(id__icontains=query) | Q(shortcut__icontains=query)
        ).values("id", "shortcut")[:20]

        for item in departments:
            suggestions.append({
                "id": item["id"],
                "text": f'{item["id"]} - {item["shortcut"]}'
            })

    return JsonResponse({"results": suggestions})

@login_required
def search_product_suggestions(request):
    query = request.GET.get("q", "").strip()
    suggestions = []

    if query:
        products = FakturowniaProduct.objects.filter(
            Q(id__icontains=query) | Q(name__icontains=query)
        ).values("id", "name")[:20]

        for item in products:
            suggestions.append({
                "id": item["id"],
                "text": f'{item["id"]} - {item["name"]}'
            })
    return JsonResponse({"results": suggestions})
    
@login_required
def fakturownia_clients_view(request):
    search_query = request.GET.get("search", "").strip()
    page_number = request.GET.get("page", 1)
    per_page = 50
    
    print(f"🔍 Search query: {search_query}")
    
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(id=int(search_query))
        clients = FakturowniaClient.objects.filter(queries)
    else:
        clients = FakturowniaClient.objects.all()
    
    clients = clients.order_by("id")
    paginator = Paginator(clients, per_page)
    page_obj = paginator.get_page(page_number)
    
    return render(request, "api/fakturownia/fakturownia_clients.html", {
        "clients": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "fakturownia_clients",
    })

@login_required
def fetch_fakturownia_clients(request):
    do_fetch_fakturownia_clients()
    return JsonResponse({
        "success": True,
        "message": "Fakturownia clients updated via web view."
    })

@login_required
def fakturownia_client_products_statistics_view(request):
    search_query = request.GET.get("search", "").strip()
    client_id = request.GET.get("client_id")
    department_id = request.GET.get("department_id")
    start_date = request.GET.get("start_date")
    end_date = request.GET.get("end_date")

    today = date.today()
    first_day_of_month = today.replace(day=1)

    if not start_date:
        start_date = first_day_of_month.isoformat()
    if not end_date:
        end_date = today.isoformat()

    invoice_positions = []
    selected_client = None
    total_price_net = total_price_gross = total_price_tax = 0
    all_total_price_net = all_total_price_gross = all_total_price_tax = 0

    # Tìm client từ search hoặc client_id
    if search_query:
        queries = Q(name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(id=int(search_query))
        client_qs = FakturowniaClient.objects.filter(queries)
        if client_qs.exists():
            selected_client = client_qs.first()

    elif client_id and client_id.isdigit():
        selected_client = FakturowniaClient.objects.filter(id=int(client_id)).first()

    # Nếu tìm được client, lọc các InvoiceInformation
    if selected_client:
        info_qs = FakturowniaInvoiceInformation.objects.filter(client_id=selected_client.id)

        if department_id and department_id.isdigit():
            info_qs = info_qs.filter(department_id=int(department_id))
        if start_date and end_date:
            info_qs = info_qs.filter(issue_date__range=[start_date, end_date])

        # Lấy tất cả positions thuộc các invoice này
        invoice_positions = FakturowniaInvoicePosition.objects.filter(invoice__in=info_qs)

        total_price_net = invoice_positions.aggregate(Sum("price_net"))["price_net__sum"] or 0
        total_price_gross = invoice_positions.aggregate(Sum("price_gross"))["price_gross__sum"] or 0
        total_price_tax = invoice_positions.aggregate(Sum("price_tax"))["price_tax__sum"] or 0
        
        all_total_price_net = invoice_positions.aggregate(Sum("total_price_net"))["total_price_net__sum"] or 0
        all_total_price_gross = invoice_positions.aggregate(Sum("total_price_gross"))["total_price_gross__sum"] or 0
        all_total_price_tax = invoice_positions.aggregate(Sum("total_price_tax"))["total_price_tax__sum"] or 0

    departments = FakturowniaDepartment.objects.all()
    department_map = {str(d.id): d for d in departments}
    invoice = FakturowniaInvoice.objects.all()
    invoice_map = {str(i.id): i for i in invoice}

    return render(request, "api/fakturownia/fakturownia_client_products_statistics.html", {
        "search_query": search_query,
        "selected_client": selected_client,
        "invoice_positions": invoice_positions,
        "total_price_net": round(total_price_net, 2),
        "total_price_gross": round(total_price_gross, 2),
        "total_price_tax": round(total_price_tax, 2),
        "all_total_price_net": round(all_total_price_net, 2),
        "all_total_price_gross": round(all_total_price_gross, 2),
        "all_total_price_tax": round(all_total_price_tax, 2),
        "departments": departments,
        "department_map": department_map,   
        "invoices": invoice,
        "invoice_map": invoice_map,
        "selected_department_id": department_id,
        "selected_client_id": client_id,
        "start_date": start_date,
        "end_date": end_date,
        "parent": "pages",
        "segment": "fakturownia_client_products_statistics",
    })
    
@login_required
def fakturownia_invoices_view(request):
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang
    
    date_from = request.GET.get("date_from", "")
    date_to = request.GET.get("date_to", "")
    
    if search_query:
        queries = Q(number__icontains=search_query) | Q(buyer_name__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(id=int(search_query))
        invoices = FakturowniaInvoice.objects.filter(queries)
    else:
        invoices = FakturowniaInvoice.objects.all()
        
    invoices = invoices.order_by("-issue_date")
    paginator = Paginator(invoices, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/fakturownia/fakturownia_invoices.html", {
        "invoices": page_obj,
        "search_query": search_query,
        "date_from": date_from,
        "date_to": date_to,
        "parent": "pages",
        "segment": "fakturownia_invoices",
    })
    
@login_required
def fetch_fakturownia_invoices(request):
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")
    page = int(request.GET.get("page", 1))

    if not date_from or not date_to:
        return JsonResponse({"error": "Missing date_from or date_to"}, status=400)

    try:
        do_fetch_fakturownia_invoices(page=page, date_from=date_from, date_to=date_to)
        return JsonResponse({"success": True, "message": "Fakturownia invoices updated via web view."})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
    
@login_required
def fakturownia_invoice_statistics_view(request):
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    department_id = request.GET.get('department_id')
    client_id = request.GET.get('client_id')
    export = request.GET.get('export')

    today = date.today()
    first_day_of_month = today.replace(day=1)

    if not start_date:
        start_date = first_day_of_month.isoformat()
    if not end_date:
        end_date = today.isoformat()

    invoices = FakturowniaInvoice.objects.all()

    if start_date and end_date:
        invoices = invoices.filter(issue_date__range=[start_date, end_date])
    if department_id and department_id.isdigit():
        invoices = invoices.filter(department_id=int(department_id))
    if client_id and client_id.isdigit():
        invoices = invoices.filter(client_id=int(client_id))
        
    invoices = invoices.order_by("-issue_date")

    # Nếu export CSV
    if export == "csv":
        return export_invoices_to_csv(invoices)

    total_net = invoices.aggregate(Sum('price_net'))['price_net__sum'] or 0
    total_gross = invoices.aggregate(Sum('price_gross'))['price_gross__sum'] or 0

    departments = FakturowniaDepartment.objects.all()
    department_map = {str(d.id): d for d in departments}
    clients = FakturowniaClient.objects.all()
    client_map = {str(c.id): c for c in clients}
    warehouses = FakturowniaWarehouse.objects.all()
    warehouse_map = {str(c.id): c for c in warehouses}

    return render(request, 'api/fakturownia/fakturownia_invoice_statistics.html', {
        'invoices': invoices,
        'departments': departments,
        'department_map': department_map,
        'clients': clients,
        'client_map': client_map,
        'warehouses': warehouses,
        'warehouse_map': warehouse_map,
        'selected_department_id': department_id,
        'selected_client_id': client_id,
        'start_date': start_date,
        'end_date': end_date,
        'total_net': round(total_net, 2),
        'total_gross': round(total_gross, 2),
        "parent": "pages",
        "segment": "fakturownia_invoice_statistics",
    })

def export_invoices_to_csv(invoices):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="fakturownia_invoices.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Invoice Number", "Department", "Client Name", "Warehouse", "Issue Date",
        "Price Net", "Price Gross"
    ])

    # Map client/department
    client_ids = set(inv.client_id for inv in invoices)
    department_ids = set(inv.department_id for inv in invoices)
    warehouse_ids = set(inv.warehouse_id for inv in invoices)

    clients = {c.id: c for c in FakturowniaClient.objects.filter(id__in=client_ids)}
    departments = {d.id: d for d in FakturowniaDepartment.objects.filter(id__in=department_ids)}
    warehouses = {w.id: w for w in FakturowniaWarehouse.objects.filter(id__in=warehouse_ids)}

    for inv in invoices:
        client = clients.get(inv.client_id)
        department = departments.get(inv.department_id)
        warehouse = warehouses.get(inv.warehouse_id)
        writer.writerow([
            inv.number,
            department.shortcut if department else "",
            client.name if client else "",
            warehouse.name if warehouse else "",
            inv.issue_date.strftime("%d/%m/%Y") if inv.issue_date else "",
            inv.price_net,
            inv.price_gross,
        ])
    return response
    
@login_required
def fakturownia_invoice_position_view(request):
    search_query = request.GET.get("search", "").strip()
    page_number = request.GET.get("page", 1)
    per_page = 50

    if search_query:
        queries = Q(name__icontains=search_query) | Q(invoice__number__icontains=search_query)
        if search_query.isdigit():
            queries |= Q(product_id=int(search_query))
        positions = FakturowniaInvoicePosition.objects.filter(queries)
    else:
        positions = FakturowniaInvoicePosition.objects.all()
    
    invoices = FakturowniaInvoice.objects.all()
    invoice_map = {str(d.id): d for d in invoices}

    positions = positions.order_by("-invoice__issue_date")
    paginator = Paginator(positions, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/fakturownia/fakturownia_invoice_position.html", {
        "positions": page_obj,
        "search_query": search_query,
        "invoices": invoices,
        "invoice_map": invoice_map,
        "parent": "pages",
        "segment": "fakturownia_invoice_positions",
    })
    
@login_required
def fetch_fakturownia_invoice_positions(request):
    invoice_id = request.GET.get("invoice_id")
    try:
        do_fetch_fakturownia_invoice_positions(invoice_id=invoice_id)
        return JsonResponse({
            "success": True,
            "message": f"Updated invoice(s) successfully."
        })
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@login_required
def fakturownia_product_position_statistics_view(request):
    search_query = request.GET.get("search", "").strip()
    positions = []
    total_quantity = 0
    total_net = 0
    total_price_net = 0
    total_gross = 0
    total_price_gross = 0
    selected_product_id = None
    selected_product_name = None
    
    invoices = FakturowniaInvoice.objects.all()
    invoice_map = {str(d.id): d for d in invoices}

    if search_query:
        if search_query.isdigit():
            selected_product_id = search_query
            # Lấy tên sản phẩm từ bảng Product
            try:
                selected_product_name = FakturowniaProduct.objects.get(id=search_query).name
            except FakturowniaProduct.DoesNotExist:
                selected_product_name = None

            # Truy vấn position nếu có
            positions = FakturowniaInvoicePosition.objects.filter(product_id=search_query).order_by("-invoice__issue_date")

        else:
            # Nếu là tên, thì tìm product_id tương ứng trước
            product = FakturowniaProduct.objects.filter(name__icontains=search_query).first()
            if product:
                selected_product_id = product.id
                selected_product_name = product.name
                positions = FakturowniaInvoicePosition.objects.filter(product_id=product.id).order_by("-invoice__issue_date")

        if positions:
            total_quantity = round(sum(p.quantity or 0 for p in positions), 2)
            total_price_net = round(sum(p.total_price_net or 0 for p in positions), 2)
            total_net = round(sum(p.price_net or 0 for p in positions), 2)
            total_price_gross = round(sum(p.total_price_gross or 0 for p in positions), 2)
            total_gross = round(sum(p.price_gross or 0 for p in positions), 2)

    return render(request, "api/fakturownia/fakturownia_product_position_statistics.html", {
        "search_query": search_query,
        "positions": positions,
        "invoice_map": invoice_map,
        "total_quantity": total_quantity,
        "total_price_net": total_price_net,
        "total_net": total_net,
        "total_price_gross": total_price_gross,
        "total_gross": total_gross,
        "selected_product_id": selected_product_id,
        "selected_product_name": selected_product_name,
        "parent": "pages",
        "segment": "fakturownia_product_statistics",
    })
    
@login_required
def fakturownia_products_view(request):
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    # Nếu có tìm kiếm, lọc theo tên hoặc ID
    if search_query:
        query = Q(name__icontains=search_query) | Q(ean_code__contains=[search_query]) | Q(code__contains=[search_query]) | Q(supplier_code__contains=[search_query])
        if search_query.isdigit():
            query |= Q(id=int(search_query))
        products = FakturowniaProduct.objects.filter(query)
    else:
        products = FakturowniaProduct.objects.all()

    # Phân trang
    paginator = Paginator(products, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/fakturownia/fakturownia_products.html", {
        "products": page_obj,  # Trả về danh sách sản phẩm đã phân trang
        "search_query": search_query,
        "parent": "pages",
        "segment": "fakturownia_products",
    })

@login_required
def fetch_fakturownia_products(request):
    page = int(request.GET.get("page", 1))
    try:
        do_fetch_fakturownia_products(page=page)
        return JsonResponse({"success": True, "message": "Fakturownia products updated via web view"})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
    
def fakturownia_warehouse_view(request):
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang
    
    if search_query:
        query = Q(name__icontains=search_query)
        if search_query.isdigit():
            query |= Q(id=int(search_query))
        warehouses = FakturowniaWarehouse.objects.filter(query)
    else:
        warehouses = FakturowniaWarehouse.objects.all()
        
    warehouses = warehouses.order_by("id")
        
    paginator = Paginator(warehouses, per_page)  
    page_obj = paginator.get_page(page_number)
    
    return render(request, "api/fakturownia/fakturownia_warehouse.html", {
        "warehouses": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "fakturownia_warehouses",
    })

@login_required
def fetch_fakturownia_warehouse(request):
    do_fetch_fakturownia_warehouse()
    return JsonResponse({
        "success": True,
        "message": "Fakturownia warehouse updated via web view"
    })

@login_required
def fakturownia_documents_warehouse_view(request):
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang
    
    if search_query:
        query = Q(number__icontains=search_query) | Q(warehouse__id__icontains=search_query) | Q(client_id__icontains=search_query) | Q(client_name__icontains=search_query)
        if search_query.isdigit():
            query |= Q(id=int(search_query))
        warehouse_documents = FakturowniaWarehouseDocument.objects.filter(query)
    else:
        warehouse_documents = FakturowniaWarehouseDocument.objects.all()
        
    warehouse_documents = warehouse_documents.order_by("-issue_date")
    paginator = Paginator(warehouse_documents, per_page)
    page_obj = paginator.get_page(page_number)
    

    return render(request, "api/fakturownia/fakturownia_documents_warehouse.html", {
        "warehouse_documents": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "fakturownia_documents_warehouse",
    })

@login_required
def fetch_fakturownia_warehouse_documents(request):
    page = int(request.GET.get("page", 1))
    try:
        do_fetch_fakturownia_warehouse_documents(page=page)
        return JsonResponse({"success": True, "message": "Fakturownia warehouse documents updated via web view"})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

@login_required
def fakturownia_actions_products_view(request):
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang
    
    if search_query:
        query = Q(product_name__icontains=search_query) | Q(warehouse_document__icontains=search_query) | Q(product__icontains=search_query) | Q(warehouse__icontains=search_query)
        if search_query.isdigit():
            query |= Q(id=int(search_query))
        warehouse_actions = FakturowniaWarehouseAction.objects.filter(query)
    else:
        warehouse_actions = FakturowniaWarehouseAction.objects.all()
        
    warehouse_actions = warehouse_actions.order_by("-created_at")
    paginator = Paginator(warehouse_actions, per_page)
    page_obj = paginator.get_page(page_number)
    
    return render(request, "api/fakturownia/fakturownia_actions_products.html", {
        "warehouse_actions": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "fakturownia_actions_products",
    })

@login_required
def fetch_all_fakturownia_warehouse_actions(request):
    do_fetch_all_fakturownia_warehouse_actions()
    return JsonResponse({
        "success": True,
        "message": "Fakturownia warehouse actions updated via web view"
    })

@login_required
@require_POST
def fetch_fakturownia_warehouse_document_by_id(request):
    try:
        payload = json.loads(request.body or "{}")
        doc_id = int(payload.get("doc_id", 0))
        if doc_id <= 0:
            return JsonResponse({"success": False, "error": "doc_id is invalid."}, status=400)

        result = do_fetch_fakturownia_doc_and_actions_by_id(doc_id)
        return JsonResponse({
            "success": True,
            "message": f"Document {result['document_id']} updated. "
                       f"Actions upserted: {result['actions_upserted']}, skipped: {result['actions_skipped']}"
        })
    except ValueError as ve:
        return JsonResponse({"success": False, "error": str(ve)}, status=404)
    except Exception as e:
        return JsonResponse({"success": False, "error": str(e)}, status=500)

    
def fakturownia_departments_view(request):
    search_query = request.GET.get("search", "").strip()  # Lấy từ khóa tìm kiếm từ query param
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang
    
    if search_query:
        query = Q(name__icontains=search_query)
        if search_query.isdigit():
            query |= Q(id=int(search_query))
        departments = FakturowniaDepartment.objects.filter(query)
    else:
        departments = FakturowniaDepartment.objects.all()
        
    departments = departments.order_by("id")
    paginator = Paginator(departments, per_page)  
    page_obj = paginator.get_page(page_number)
    
    return render(request, "api/fakturownia/fakturownia_departments.html", {
        "departments": page_obj,
        "search_query": search_query,
        "parent": "pages",
        "segment": "fakturownia_departments",
    })

@login_required
def fetch_fakturownia_departments(request):
    do_fetch_fakturownia_departments()
    return JsonResponse({
        "success": True,
        "message": "Fakturownia departments updated via web view"
    })

DEC4 = Decimal("0.0001")
DEC6 = Decimal("0.000001")

@login_required
def fakturownia_document_detail(request, doc_id: int):
    doc = get_object_or_404(
        FakturowniaWarehouseDocument.objects.select_related("warehouse"),
        pk=doc_id
    )
    actions = (
        FakturowniaWarehouseAction.objects
        .filter(warehouse_document=doc, deleted=False)
        .order_by("row_no", "id")
    )

    doty_wh = resolve_doty_warehouse_from_faktu(doc.warehouse)
    cloud_id = getattr(doty_wh, "cloud_id", None)
    locked = is_document_locked(doc)

    existing = {
        s.action_id: s for s in DocumentLineSelection.objects
        .filter(warehouse_document=doc)
        .select_related("dotykacka_product", "action")
    }

    # ============ POST ============
    if request.method == "POST":
        submit = request.POST.get("submit_action")

        if locked:
            messages.warning(request, "Document is already synced and locked. No further changes are allowed.")
            return redirect("api:fakturownia_document_detail", doc_id=doc.id)

        saved = 0
        for act in actions:
            dp_id   = request.POST.get(f"doty_{act.id}")
            qty_raw = request.POST.get(f"qty_{act.id}")  # QTY DOTY (hidden)
            pkg_raw = request.POST.get(f"pkg_{act.id}")  # Quantity/Package (hiển thị)
            vat_raw = request.POST.get(f"vat_{act.id}")

            if not dp_id and not qty_raw and not pkg_raw and not vat_raw:
                continue

            try:
                doty_prod = DotykackaProduct.objects.get(product_id=int(dp_id))
            except Exception:
                continue

            # QTY DOTY
            qty = None
            if qty_raw not in (None, ""):
                try:
                    qty = Decimal(qty_raw)
                except Exception:
                    qty = None
            if qty is None:
                try:
                    pkg_in = Decimal(pkg_raw or "0")
                except Exception:
                    pkg_in = Decimal("0")
                fx_qty = act.quantity or Decimal("0")
                qty = (pkg_in * fx_qty).quantize(DEC6)

            # VAT
            vat = None
            if vat_raw not in (None, ""):
                try:
                    vat = Decimal(vat_raw)
                except Exception:
                    vat = None

            # Đơn giá/đơn vị DOTY từ giá package
            fx_qty = act.quantity or Decimal("0")
            pkg_for_price = (qty / fx_qty) if (fx_qty and fx_qty != 0) else Decimal("0")

            pnet_pkg   = act.purchase_price_net   or Decimal("0")
            pgross_pkg = act.purchase_price_gross or Decimal("0")
            price_net_doty   = (pnet_pkg / pkg_for_price).quantize(DEC4, rounding=ROUND_HALF_UP) if pkg_for_price > 0 else Decimal("0")
            price_gross_doty = (pgross_pkg / pkg_for_price).quantize(DEC4, rounding=ROUND_HALF_UP) if pkg_for_price > 0 else Decimal("0")

            # Lưu selection
            sel, _ = DocumentLineSelection.objects.update_or_create(
                action=act,
                defaults={
                    "warehouse_document": doc,
                    "dotykacka_product": doty_prod,
                    "quantity": qty,
                    "unit_price_net_doty": price_net_doty,
                    "unit_price_gross_doty": price_gross_doty,
                    "vat_override": vat,
                    "status": "selected",
                    "updated_by": request.user,
                    "created_by": request.user,
                }
            )
            existing[act.id] = sel
            saved += 1

            # Map 1-1 nếu có FK sản phẩm Fakturownia
            if getattr(act, "product_id", None):
                ProductLink.objects.update_or_create(
                    fakturownia=act.product,
                    defaults={
                        "dotykacka": doty_prod,
                        "active": True,
                        "source": "manual",
                        "created_by": request.user,
                        "updated_by": request.user,
                    }
                )

            # GHI NHỚ ALIAS + default_pkg (để lần sau auto-fill)
            fp = make_fingerprint(act.product_name or "")
            default_pkg = (qty / fx_qty).quantize(DEC6) if fx_qty else Decimal("0")
            ProductAlias.objects.update_or_create(
                cloud_id=doty_prod.cloud_id,
                fingerprint=fp,
                supplier_id=getattr(doc, "supplier", None),
                defaults={
                    "dotykacka": doty_prod,
                    "active": True,
                    "default_pkg": default_pkg,
                }
            )

        if submit == "save":
            messages.success(request, f"Saved {saved} lines.")
            return redirect("api:fakturownia_document_detail", doc_id=doc.id)

        if submit == "done":
            if is_document_locked(doc):
                messages.warning(request, "Document is already synced and locked.")
                return redirect("api:fakturownia_document_detail", doc_id=doc.id)

            if not doty_wh:
                messages.error(request, "Fakturownia warehouse NOT linked to Dotykačka. Please map warehouse (WarehouseLink) first.")
                return redirect("api:fakturownia_document_detail", doc_id=doc.id)

            selections = (
                DocumentLineSelection.objects
                .select_related("action", "dotykacka_product")
                .filter(warehouse_document=doc, status="selected")
            )

            ok, resp = post_stockups_for_document(doc, selections, doty_wh, user_display=request.user)
            if ok:
                now_ts = timezone.now()
                for sel in selections:
                    sel.status = "synced"
                    sel.doty_target_resource = "stockup"
                    sel.synced_at = now_ts
                    sel.updated_by = request.user
                    sel.save(update_fields=["status","doty_target_resource","synced_at","updated_by","updated_at"])
                if hasattr(doc, "synced"):
                    doc.synced = True
                    doc.save(update_fields=["synced"])
                messages.success(request, "✅ Stockups successful!")
            else:
                messages.error(request, f"❌ Stockups error: {resp}")
            return redirect("api:fakturownia_document_detail", doc_id=doc.id)

    # ============ GET ============
    rows = []
    idx = None
    for act in actions:
        sel = existing.get(act.id)

        pre_id = pre_text = pre_unit = ""
        pkg_value = ""   # sẽ ưu tiên: selection → alias.default_pkg → ""

        if sel and sel.dotykacka_product:
            dp = sel.dotykacka_product
            pre_id = dp.product_id
            pre_text = f"[{dp.product_id}] {dp.name or ''}"
            pre_unit = dp.unit or ""
            if sel.quantity and act.quantity:
                try:
                    pkg_value = (sel.quantity / act.quantity).quantize(DEC6)
                except Exception:
                    pkg_value = ""

        else:
            # 1) Nếu có ProductLink
            dp = None
            if getattr(act, "product_id", None):
                link = (
                    ProductLink.objects
                    .filter(fakturownia=act.product, active=True)
                    .select_related("dotykacka")
                    .first()
                )
                if link and link.dotykacka:
                    dp = link.dotykacka
                    pre_id = dp.product_id
                    pre_text = f"[{dp.product_id}] {dp.name or ''}"
                    pre_unit = dp.unit or ""

            # 2) Dù có/không có Link, vẫn thử tìm Alias (ghi nhớ theo fingerprint)
            alias = None
            if doty_wh:
                fp = make_fingerprint(act.product_name or "")
                alias = (
                    ProductAlias.objects
                    .filter(cloud_id=doty_wh.cloud_id, fingerprint=fp, active=True)
                    .select_related("dotykacka")
                    .first()
                )
            if alias and alias.dotykacka:
                dp = alias.dotykacka
                pre_id = dp.product_id
                pre_text = f"[{dp.product_id}] {dp.name or ''} (alias)"
                pre_unit = dp.unit or ""
                # nếu chưa có pkg_value từ selection, dùng default_pkg đã nhớ
                if not pkg_value and alias.default_pkg and alias.default_pkg > 0:
                    pkg_value = alias.default_pkg

            # 3) Nếu vẫn rỗng → thử fuzzy
            if not pre_id:
                try:
                    idx = idx or get_doty_index()
                    cands = idx.suggest(act.product_name or "", topk=1)
                    if cands and cands[0][0] >= 0.75:
                        score, doty_pid, doty_name = cands[0]
                        pre_id = doty_pid
                        pre_text = f"[{doty_pid}] {doty_name} (AI {score:.2f})"
                except Exception:
                    pass

        rows.append({
            "act": act,
            "sel": sel,
            "pre_id": pre_id,
            "pre_text": pre_text,
            "pre_unit": pre_unit,
            "pkg_value": pkg_value,
            "fx_qty": act.quantity or 0,
            "pnet_pkg": act.purchase_price_net or 0,
            "pgross_pkg": act.purchase_price_gross or 0,
        })

    return render(request, "api/fakturownia/warehouse_document_detail.html", {
        "doc": doc,
        "doty_wh": doty_wh,
        "cloud_id": cloud_id,
        "rows": rows,
        "locked": locked,
        "parent": "pages",
        "segment": "fakturownia_document_detail",
    })

@login_required
def search_doty_products(request):
    q = (request.GET.get("term") or request.GET.get("q") or "").strip()
    cloud_id = request.GET.get("cloud_id")
    page = int(request.GET.get("page") or 1)
    PAGE_SIZE = 20

    if not cloud_id:
        return JsonResponse({"results": [], "pagination": {"more": False}})

    qs = DotykackaProduct.objects.filter(cloud_id=cloud_id, deleted=False)

    if q:
        flt = Q(name__icontains=q) | Q(supplier_product_code__icontains=q)
        if q.isdigit():
            flt |= Q(product_id=int(q))
        qs = qs.filter(flt)

    start = (page - 1) * PAGE_SIZE
    items = list(qs.order_by("name")[start:start + PAGE_SIZE + 1])

    more = len(items) > PAGE_SIZE
    items = items[:PAGE_SIZE]

    results = [
        {"id": p.product_id, "text": f"[{p.product_id}] {p.name or ''}", "unit": p.unit or ""}
        for p in items
    ]
    return JsonResponse({"results": results, "pagination": {"more": more}})

@login_required
@require_POST
def fakturow_autosave_line(request, doc_id: int, act_id: int):
    doc = get_object_or_404(FakturowniaWarehouseDocument, pk=doc_id)

    if is_document_locked(doc):
        return JsonResponse({"ok": False, "message": "Document is locked (already synced)."}, status=400)

    act = get_object_or_404(
        FakturowniaWarehouseAction,
        pk=act_id,
        warehouse_document=doc,
        deleted=False
    )

    try:
        payload = json.loads(request.body or "{}")
    except Exception:
        payload = {}

    pkg_raw  = str(payload.get("pkg") or "0")
    doty_id  = payload.get("doty_id") or None

    try:
        pkg = Decimal(pkg_raw)
    except Exception:
        pkg = Decimal("0")

    fx_qty = act.quantity or Decimal("0")
    qty_doty = (pkg * fx_qty).quantize(DEC6, rounding=ROUND_HALF_UP)

    pnet_pkg   = act.purchase_price_net   or Decimal("0")
    pgross_pkg = act.purchase_price_gross or Decimal("0")
    price_net_doty   = (pnet_pkg / pkg).quantize(DEC4, rounding=ROUND_HALF_UP) if pkg > 0 else Decimal("0")
    price_gross_doty = (pgross_pkg / pkg).quantize(DEC4, rounding=ROUND_HALF_UP) if pkg > 0 else Decimal("0")

    unit = ""
    status = "-"

    if doty_id:
        doty_prod = DotykackaProduct.objects.filter(product_id=int(doty_id)).first()
        if doty_prod:
            unit = doty_prod.unit or ""
            sel, _ = DocumentLineSelection.objects.update_or_create(
                action=act,
                defaults={
                    "warehouse_document": doc,
                    "dotykacka_product": doty_prod,
                    "quantity": qty_doty,
                    "unit_price_net_doty": price_net_doty,
                    "unit_price_gross_doty": price_gross_doty,
                    "status": "selected",
                    "updated_by": request.user,
                    "created_by": request.user,
                }
            )
            status = sel.status

            # 1-1 link (nếu có)
            if getattr(act, "product_id", None):
                ProductLink.objects.update_or_create(
                    fakturownia=act.product,
                    defaults={
                        "dotykacka": doty_prod,
                        "active": True,
                        "source": "manual",
                        "created_by": request.user,
                        "updated_by": request.user,
                    }
                )
            # 🔴 Ghi nhớ alias + default_pkg
            fp = make_fingerprint(act.product_name or "")
            ProductAlias.objects.update_or_create(
                cloud_id=doty_prod.cloud_id,
                fingerprint=fp,
                supplier_id=getattr(act.warehouse_document, "supplier", None),
                defaults={"dotykacka": doty_prod, "active": True, "default_pkg": pkg},
            )
        else:
            DocumentLineSelection.objects.filter(action=act, warehouse_document=doc).delete()
    else:
        DocumentLineSelection.objects.filter(action=act, warehouse_document=doc).delete()

    return JsonResponse({
        "ok": True,
        "qty_doty": f"{qty_doty:.6f}",
        "price_net_doty": f"{price_net_doty:.4f}",
        "price_gross_doty": f"{price_gross_doty:.4f}",
        "unit": unit,
        "status": status,
    })