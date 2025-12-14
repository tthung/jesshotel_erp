import requests
from django.http import HttpResponseBase
from django.conf import settings
from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from api.models import DotykackaProduct, DotykackaCategory, DotykackaTable
from nem.models import Table, OrderItem, TableBill, Guest
from nem.serializers import DotykackaProductSerializer, DotykackaCategorySerializer, DotykackaTableSerializer
from api.utils.dotykacka_access_token import get_access_token
from django.shortcuts import get_object_or_404

class DotykackaTableViewSet(viewsets.ModelViewSet):
    queryset = DotykackaTable.objects.filter(branch_id=152813558, display=True).order_by('name')
    serializer_class = DotykackaTableSerializer

class DotykackaProductListView(APIView):
    def get(self, request):
        products = DotykackaProduct.objects.all().filter(display=True)
        paginator = PageNumberPagination()
        paginator_products = paginator.paginate_queryset(products, request)
        serializer = DotykackaProductSerializer(paginator_products, many=True)
        return paginator.get_paginated_response(serializer.data)
    
class DotykackaCategoryListView(APIView):
    def get(self, request):
        categories = DotykackaCategory.objects.all().filter(display=True)
        paginator = PageNumberPagination()
        paginator_categories = paginator.paginate_queryset(categories, request)
        serializer = DotykackaCategorySerializer(paginator_categories, many=True)
        return paginator.get_paginated_response(serializer.data)
    
class CreateOrderToPOSView(APIView):
    def post(self, request, table_id):
        user = request.user
        table = get_object_or_404(Table, id=table_id)

        # ⛑️ FIX: tránh MultipleObjectsReturned
        guest = (
            Guest.objects
            .filter(table=table, is_confirmed=True, is_billed=False, is_active=True, is_cancel=False)
            .order_by('-is_host', 'joined_at')   # ưu tiên host, sau đó đến khách vào sớm
            .first()
        )
        if not guest:
            return Response({"error": "No active confirmed guest on this table"}, status=400)

        if not table.dotykacka_table:
            return Response({"error": "This table is still not link with POS table"}, status=400)

        doty_table = table.dotykacka_table
        employee = user.dotykacka_employee
        if not employee or not employee.employee_id:
            return Response({"error": "User is still not link with POS employee"}, status=400)

        items = OrderItem.objects.filter(table=table, is_billed=False, delete=False)
        if not items.exists():
            return Response({"error": "No items to send"}, status=400)

        payload = {
            "action": "order/create",
            "table-id": doty_table.id,
            "user-id": int(employee.employee_id),
            "note": f"Order from WebApp - {user.name}",
            "external-id": f"web-{table.id}-{table.created_at.timestamp() if hasattr(table, 'created_at') else ''}",
            "items": [],
            "lock": True
        }
        
        access_token, cloud_id, auth = get_access_token()
        if isinstance(access_token, HttpResponseBase):
            return access_token
        if not access_token:
            access_token, cloud_id, auth = get_access_token(force_refresh=True)

        API_URL = f"{settings.DOTYKACKA_API_URL}{cloud_id}/branches/{doty_table.branch_id}/pos-actions"
        headers = { "Authorization": f"Bearer {access_token}" }

        r = requests.post(API_URL, json=payload, headers=headers)
        result = r.json()
        if r.status_code == 403 and result.get("reason") == "ACCESS_TOKEN_EXPIRED":
            access_token, cloud_id, auth = get_access_token(force_refresh=True)
            headers = { "Authorization": f"Bearer {access_token}" }
            r = requests.post(API_URL, json=payload, headers=headers)
            result = r.json()
        
        order_id = result.get("order", {}).get("id")
        if not order_id:
            return Response({"error": "Can't create order on POS", "detail": result}, status=400)
        
        tablebill, created = TableBill.objects.get_or_create(
            table=table,
            is_active=True,
            defaults={"total_price": 0}
        )
        tablebill.pos_order_id = order_id
        tablebill.issue_by = user
        tablebill.created_by = user
        tablebill.updated_by = user
        tablebill.save()
        
        # ⛑️ CẬP NHẬT CHO TOÀN BỘ KHÁCH ĐANG ACTIVE
        Guest.objects.filter(table=table, is_billed=False, is_active=True, is_cancel=False)\
            .update(dotykacka_order_id=order_id)

        # 2) add items
        item_payload = {
            "action": "order/add-item",
            "order-id": order_id,
            "items": [],
            "lock": True
        }
        for item in items:
            item_payload["items"].append({
                "id": item.product.product_id,
                "qty": item.quantity,
                "note": item.note or "",
                "manual-price": float(item.price_gross),
                "discount-percent": 0,
            })
            item.pos_action = True
            item.dotykacka_order_id = order_id
            item.save()

        r2 = requests.post(API_URL, json=item_payload, headers=headers)
        res2 = r2.json()

        return Response({"order_id": order_id, "items_result": res2, "detail": result}, status=201)
    
class AddItemsToPOSOrderView(APIView):
    def post(self, request, table_id):
        user = request.user
        table = get_object_or_404(Table, id=table_id)
        tablebill = get_object_or_404(TableBill, table=table, is_active=True)

        if not tablebill.pos_order_id:
            return Response({"error": "This table order is not created on POS"}, status=400)

        items = OrderItem.objects.filter(
            table=table, is_billed=False, delete=False, pos_action=False
        )

        if not items.exists():
            return Response({"error": "This table order is not have new items to send to POS"}, status=400)

        access_token, cloud_id, auth = get_access_token()
        if not access_token:
            access_token, cloud_id, auth = get_access_token(force_refresh=True)

        doty_table = table.dotykacka_table
        API_URL = f"{settings.DOTYKACKA_API_URL}{cloud_id}/branches/{doty_table.branch_id}/pos-actions"
        headers = {"Authorization": f"Bearer {access_token}"}

        payload = {
            "action": "order/add-item",
            "order-id": tablebill.pos_order_id,
            "items": [],
            "lock": True
        }

        for item in items:
            payload["items"].append({
                "id": item.product.product_id,
                "qty": item.quantity,
                "note": item.note or "",
                "manual-price": float(item.price_gross),
                "discount-percent": 0,
            })
            item.pos_action = True
            item.dotykacka_order_id = tablebill.pos_order_id
            item.save()
            
        tablebill.updated_by = user
        tablebill.save()
            
        r = requests.post(API_URL, json=payload, headers=headers)
        
        if r.status_code == 403 and r.json().get("reason") == "ACCESS_TOKEN_EXPIRED":
            access_token, cloud_id, auth = get_access_token(force_refresh=True)
            headers = { "Authorization": f"Bearer {access_token}" }
            r = requests.post(API_URL, json=payload, headers=headers)
            
        return Response({"status": "added", "result": r.json()}, status=200)
    
class IssueAndPayOrderToPOSView(APIView):
    def post(self, request, table_id):
        user = request.user
        payment_method_id = request.data.get("payment_method_id")  # e.g. 900000001 (cash)

        if not payment_method_id:
            return Response({"error": "Missing payment method"}, status=400)

        table = get_object_or_404(Table, id=table_id)
        tablebill = get_object_or_404(TableBill, table=table, is_active=True)

        if not tablebill.pos_order_id or not table.dotykacka_table:
            return Response({"error": "Order not found on POS or table not linked"}, status=400)

        access_token, cloud_id, auth = get_access_token()
        if not access_token:
            access_token, cloud_id, auth = get_access_token(force_refresh=True)

        API_URL = f"{settings.DOTYKACKA_API_URL}{cloud_id}/branches/{table.dotykacka_table.branch_id}/pos-actions"
        headers = {"Authorization": f"Bearer {access_token}"}

        payload = {
            "action": "order/issue-and-pay",
            "order-id": tablebill.pos_order_id,
            "payment-method-id": int(payment_method_id),
            "take-away": False,
            "print-type": "local",
            "print-config": {}
        }

        r = requests.post(API_URL, json=payload, headers=headers)
        res = r.json()

        if res.get("code") != 0:
            return Response({
                "status": "error",
                "message": "POS failed to issue and pay",
                "response": res
            }, status=400)

        # ✅ Update OrderItem & TableBill
        items = OrderItem.objects.filter(table=table, is_billed=False, delete=False, pos_action=True)
        for item in items:
            item.is_billed = True
            item.save()

        total = sum([item.price_gross * item.quantity for item in items])
        host = Guest.objects.filter(table=table, is_host=True).first()

        tablebill.total_price = total
        tablebill.host = host
        tablebill.updated_by = user
        tablebill.save()

        return Response({
            "status": "success",
            "message": "Order issued & paid",
            "total_price": total,
            "payment_method_id": payment_method_id
        }, status=200)