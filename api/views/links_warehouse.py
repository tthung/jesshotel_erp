# links_warehouse.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.timezone import now
from django.contrib import messages
from api.models import (WarehouseLink, FakturowniaWarehouse, DotykackaWarehouse)
from accounts.logging_utils import log_event
import logging

logger = logging.getLogger(__name__)

@login_required
def link_warehouse_views(request):
    link_warehouses = WarehouseLink.objects.all()
    fakturownia_warehouses = FakturowniaWarehouse.objects.all()
    dotykacka_warehouses = DotykackaWarehouse.objects.all()

    return render(request, 'api/links_warehouse.html', {
        'link_warehouses': link_warehouses,
        'fakturownia_warehouses': fakturownia_warehouses,
        'dotykacka_warehouses': dotykacka_warehouses,
        'parent': 'pages',
        'segment': 'links_warehouse',
    })

@login_required
def add_link_warehouse(request):
    if request.method == "POST":
        fakturownia_warehouse_id = request.POST.get('fakturownia_warehouse')
        dotykacka_warehouse_id = request.POST.get('dotykacka_warehouse')
        active = request.POST.get('active', False) == 'on'
        source = request.POST.get("source", "manual")
        reason = request.POST.get("reason", "")
        dot_etag = request.POST.get("dot_etag", "")
        fak_etag = request.POST.get("fak_etag", "")

        if not fakturownia_warehouse_id:
            messages.error(request, 'Error: Fakturownia warehouse is required!')
            return redirect('api:link_warehouse_views')

        if not dotykacka_warehouse_id:
            messages.error(request, 'Error: Dotykacka warehouse is required!')
            return redirect('api:link_warehouse_views')

        try:
            fakturownia_warehouse = FakturowniaWarehouse.objects.get(id=fakturownia_warehouse_id)
            dotykacka_warehouse = DotykackaWarehouse.objects.get(warehouse_id=dotykacka_warehouse_id)

            # Tạo TaskTemplate mới
            link_warehouse = WarehouseLink.objects.create(
                dotykacka=dotykacka_warehouse,
                fakturownia=fakturownia_warehouse,
                active=active,
                source=source,
                reason=reason,
                dot_etag=dot_etag,
                fak_etag=fak_etag,
                created_by=request.user,
                updated_by=request.user,
                created_at=now(),
                updated_at=now()
            )

            # Ghi log sự kiện
            log_event(request.user, 'Add Link Warehouse', link_warehouse, request=request)
            messages.success(request, 'Link warehouse added successfully!')

        except FakturowniaWarehouse.DoesNotExist:
            messages.error(request, 'Error: Fakturownia warehouse not found!')
        except DotykackaWarehouse.DoesNotExist:
            messages.error(request, 'Error: Dotykacka warehouse not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

        return redirect('api:link_warehouse_views')

    return redirect('api:link_warehouse_views')

@login_required
def edit_link_warehouse(request):
    if request.method == "POST":
        link_warehouse_id = request.POST.get('link_warehouse_id')
        fakturownia_warehouse_id = request.POST.get('fakturownia_warehouse')
        dotykacka_warehouse_id = request.POST.get('dotykacka_warehouse')
        active = request.POST.get('active', False) == 'on'
        source = request.POST.get("source", "manual")
        reason = request.POST.get("reason", "")
        dot_etag = request.POST.get("dot_etag", "")
        fak_etag = request.POST.get("fak_etag", "")

        try:
            link_warehouse = WarehouseLink.objects.get(id=link_warehouse_id)
            fakturownia_warehouse = FakturowniaWarehouse.objects.get(id=fakturownia_warehouse_id)
            dotykacka_warehouse = DotykackaWarehouse.objects.get(warehouse_id=dotykacka_warehouse_id)

            link_warehouse.dotykacka = dotykacka_warehouse
            link_warehouse.fakturownia = fakturownia_warehouse
            link_warehouse.active = active
            link_warehouse.source = source
            link_warehouse.reason = reason
            link_warehouse.dot_etag = dot_etag
            link_warehouse.fak_etag = fak_etag
            link_warehouse.update_by = request.user
            link_warehouse.updated_at = now()
            link_warehouse.save()

            log_event(request.user, 'Edit Link Warehouse', link_warehouse, request=request)
            messages.success(request, 'Link warehouse updated successfully!')

        except WarehouseLink.DoesNotExist:
            messages.error(request, 'Error: Link warehouse not found!')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')

    return redirect('api:link_warehouse_views')

@login_required
def delete_link_warehouse(request, pk):
    link_warehouse = get_object_or_404(WarehouseLink, pk=pk)
    link_warehouse.delete()
    log_event(request.user, 'Delete Link Warehouse', link_warehouse, request=request)
    return redirect('api:link_warehouse_views')