# api/views/purchase_views.py
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import render, redirect, get_object_or_404
from django.template.loader import render_to_string
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.core.paginator import Paginator
from weasyprint import HTML, CSS
from decimal import Decimal, ROUND_HALF_UP

from api.models import (
    FakturowniaClient,
    FakturowniaProduct,
    FakturowniaInvoicePosition,
    FakturowniaInvoiceInformation,
    FakturowniaWarehouse,
    PurchaseRequest, 
    PurchaseRequestItem
)

@login_required
def pr_list_view(request):
    search_query = request.GET.get("search", "").strip()
    status = (request.GET.get("status") or "").strip()
    
    page_number = request.GET.get("page", 1)  # Lấy số trang từ query param, mặc định là 1
    per_page = 50  # Số lượng sản phẩm mỗi trang

    prs = PurchaseRequest.objects.select_related("supplier", "created_by").order_by("-created_at")
    if search_query:
        prs = prs.filter(Q(supplier__name__icontains=search_query) | Q(id__icontains=search_query))
    if status:
        prs = prs.filter(status=status)
        
    paginator = Paginator(prs, per_page)
    page_obj = paginator.get_page(page_number)

    return render(request, "api/purchase/pr_list.html", {
        "prs": page_obj,
        "status": status,
        "search_query": search_query,
        "parent": "pages",
        "segment": "purchase_requests",
    })


@login_required
def pr_create_view(request):
    """
    GET: hiển thị form tạo PR
    POST: lưu PR + items
    """
    if request.method == "GET":
        suppliers = FakturowniaClient.objects.all().order_by("name")[:200]  # initial list; tìm kiếm AJAX vẫn dùng
        warehouses = FakturowniaWarehouse.objects.all().order_by("name")
        return render(request, "api/purchase/pr_form.html", {
            "suppliers": suppliers,
            "warehouses": warehouses,
            "parent": "pages",
            "segment": "purchase_requests",
        })

    # POST
    try:
        with transaction.atomic():
            supplier_id = int(request.POST.get("supplier_id"))
            warehouse_id = request.POST.get("warehouse_id") or None
            note = request.POST.get("note", "").strip()

            supplier = get_object_or_404(FakturowniaClient, pk=supplier_id)
            warehouse = None
            if warehouse_id:
                warehouse = get_object_or_404(FakturowniaWarehouse, pk=int(warehouse_id))

            pr = PurchaseRequest.objects.create(
                supplier=supplier,
                note=note,
                created_by=request.user,
                target_warehouse=warehouse,
                status=PurchaseRequest.Status.DRAFT,
            )

            # Dữ liệu mảng các dòng
            product_ids = request.POST.getlist("item_product_id[]")
            product_names = request.POST.getlist("item_product_name[]")
            quantities = request.POST.getlist("item_quantity[]")
            units = request.POST.getlist("item_unit[]")
            notes = request.POST.getlist("item_note[]")
            last_net = request.POST.getlist("item_last_price_net[]")
            vats = request.POST.getlist("item_vat[]")
            last_gross = request.POST.getlist("item_last_price_gross[]")

            row_no = 0
            for i in range(len(product_ids)):
                pid_raw = (product_ids[i] or "").strip()
                if not pid_raw:
                    continue
                row_no += 1
                try:
                    product = FakturowniaProduct.objects.get(pk=int(pid_raw))
                except FakturowniaProduct.DoesNotExist:
                    # Cho phép lưu khi user chỉ gõ tên (không match id), nếu muốn bắt buộc có id thì raise
                    product = None

                q = Decimal((quantities[i] or "0").replace(",", ".")) if i < len(quantities) else Decimal("0")
                unit = (units[i] or "").strip() if i < len(units) else ""
                inote = (notes[i] or "").strip() if i < len(notes) else ""
                pname = (product_names[i] or "").strip() if i < len(product_names) else (product.name if product else "")

                _ln = Decimal((last_net[i] or "0").replace(",", ".")) if i < len(last_net) else Decimal("0")
                _vat = Decimal((vats[i] or "0").replace(",", ".")) if i < len(vats) else Decimal("0")
                _lg = Decimal((last_gross[i] or "0").replace(",", ".")) if i < len(last_gross) else Decimal("0")

                PurchaseRequestItem.objects.create(
                    pr=pr,
                    product=product,
                    product_name=pname,
                    quantity=q,
                    unit=unit,
                    note=inote,
                    last_price_net=_ln,
                    vat=_vat,
                    last_price_gross=_lg,
                    row_no=row_no,
                )

        return redirect("api:pr_detail_view", pk=pr.id)
    except Exception as e:
        return HttpResponseBadRequest(str(e))


@login_required
def pr_detail_view(request, pk: int):
    pr = get_object_or_404(PurchaseRequest.objects.select_related("supplier", "created_by", "approved_by"), pk=pk)
    return render(request, "api/purchase/pr_detail.html", {
        "pr": pr,
        "items": pr.items.select_related("product").all(),
        "parent": "pages",
        "segment": "purchase_requests",
    })


@login_required
@require_POST
def pr_submit_view(request, pk: int):
    pr = get_object_or_404(PurchaseRequest, pk=pk)
    if pr.status != PurchaseRequest.Status.DRAFT:
        return JsonResponse({"ok": False, "message": "Chỉ gửi khi đang ở trạng thái Nháp / Send only when in Draft status."}, status=400)
    pr.status = PurchaseRequest.Status.SUBMITTED
    pr.save(update_fields=["status", "updated_at"])
    return JsonResponse({"ok": True, "message": "Đã gửi yêu cầu chờ duyệt / Request sent successfully."})


@login_required
@require_POST
def pr_approve_view(request, pk: int):
    pr = get_object_or_404(PurchaseRequest, pk=pk)
    if pr.status != PurchaseRequest.Status.SUBMITTED:
        return JsonResponse({"ok": False, "message": "Chỉ duyệt khi đang ở trạng thái Chờ duyệt / Approve only when in Submitted status."}, status=400)
    pr.status = PurchaseRequest.Status.APPROVED
    pr.approved_by = request.user
    pr.approved_at = timezone.now()
    pr.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    return JsonResponse({"ok": True, "message": "Đã duyệt phiếu / Request approved successfully."})


@login_required
@require_POST
def pr_reject_view(request, pk: int):
    pr = get_object_or_404(PurchaseRequest, pk=pk)
    if pr.status not in (PurchaseRequest.Status.SUBMITTED, PurchaseRequest.Status.APPROVED):
        return JsonResponse({"ok": False, "message": "Trạng thái không hợp lệ để từ chối / Invalid status to reject."}, status=400)
    pr.status = PurchaseRequest.Status.REJECTED
    pr.approved_by = request.user
    pr.approved_at = timezone.now()
    pr.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    return JsonResponse({"ok": True, "message": "Đã từ chối phiếu / Request rejected successfully."})


@login_required
def search_supplier_products(request):
    q = (request.GET.get("q") or "").strip()
    supplier_id = request.GET.get("supplier_id")
    limit = int(request.GET.get("limit") or 20)

    if not supplier_id or not supplier_id.isdigit():
        return JsonResponse({"results": []})

    supplier_id = int(supplier_id)

    # Lấy các product_id đã từng xuất hiện trong hoá đơn của supplier này
    info_qs = FakturowniaInvoiceInformation.objects.filter(client_id=supplier_id).values_list("id", flat=True)
    pos_qs = FakturowniaInvoicePosition.objects.filter(invoice_id__in=list(info_qs))

    if q:
        # Lọc theo id hoặc tên sản phẩm
        if q.isdigit():
            pos_qs = pos_qs.filter(Q(product_id=int(q)) | Q(name__icontains=q))
        else:
            pos_qs = pos_qs.filter(name__icontains=q)

    pos_qs = pos_qs.order_by("-invoice__issue_date").values("product_id", "name", "price_net", "price_gross", "tax")[:200]

    # gom theo product_id lần gần nhất
    seen = set()
    results = []
    for p in pos_qs:
        pid = p["product_id"]
        if not pid or pid in seen:
            continue
        seen.add(pid)
        # Get unit/name từ FakturowniaProduct nếu có
        fp = FakturowniaProduct.objects.filter(pk=pid).first()
        results.append({
            "id": pid,
            "text": f"[{pid}] {(fp.name if fp and fp.name else p['name']) or ''}",
            "unit": getattr(fp, "quantity_unit", "") or "",
            "last_price_net": str(p.get("price_net") or getattr(fp, "price_net", "") or ""),
            "vat": str(p.get("tax") or getattr(fp, "tax", "") or ""),
            "last_price_gross": str(p.get("price_gross") or getattr(fp, "price_gross", "") or ""),
        })
        if len(results) >= limit:
            break

    return JsonResponse({"results": results})

@login_required
def pr_export_pdf(request, pk: int):
    pr = get_object_or_404(
        PurchaseRequest.objects.select_related("supplier", "created_by", "approved_by"),
        pk=pk
    )

    # Chỉ cho export khi đã duyệt
    if pr.status != PurchaseRequest.Status.APPROVED:
        return HttpResponseBadRequest("Chỉ xuất PDF khi phiếu đã được duyệt / Export PDF only when in Approved status.")

    items = list(pr.items.select_related("product").all())

    # Tính tổng
    total_net = Decimal("0")
    total_vat = Decimal("0")
    total_gross = Decimal("0")

    rows = []
    for idx, it in enumerate(items, start=1):
        q = it.quantity or Decimal("0")
        net_u = (it.last_price_net or Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        vat_pct = it.vat or Decimal("0")  # ví dụ: 8, 23
        net = (q * net_u).quantize(Decimal("0.01"))
        vat_amt = (net * vat_pct / Decimal("100")).quantize(Decimal("0.01"))
        gross = (net + vat_amt).quantize(Decimal("0.01"))

        total_net += net
        total_vat += vat_amt
        total_gross += gross

        rows.append({
            "stt": idx,
            "product_code": (it.product.id if it.product else ""),
            "product_name": it.product_name or (it.product.name if it.product else ""),
            "unit": it.unit or "",
            "quantity": q,
            "unit_net": net_u,
            "vat_pct": vat_pct,
            "line_net": net,
            "line_vat": vat_amt,
            "line_gross": gross,
            "note": it.note or ""
        })

    context = {
        "pr": pr,
        "rows": rows,
        "total_net": total_net.quantize(Decimal("0.01")),
        "total_vat": total_vat.quantize(Decimal("0.01")),
        "total_gross": total_gross.quantize(Decimal("0.01")),
        "today": timezone.localtime(),
        "base_url": request.build_absolute_uri("/"),
    }

    html = render_to_string("api/purchase/pr_pdf.html", context)
    pdf = HTML(string=html, base_url=context["base_url"]).write_pdf(
        stylesheets=[CSS(string="""
            @page { size: A4; margin: 16mm 12mm; }
            * { -weasy-hyphens: auto; }
        """)]
    )

    filename = f"PR-{pr.id}-{pr.request_date:%Y%m%d}.pdf"
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp
