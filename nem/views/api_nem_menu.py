from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.db import transaction
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db.models import Q
from nem.models import Table, Guest, OrderItem, Location, Restaurant, Discount, PendingDiscount, TableBill, TableClaim
from nem.serializers import GuestSerializer, OrderItemSerializer, LocationSerializer, RestaurantSerializer, TableSerializer, DiscountSerializer
from io import BytesIO
from urllib.parse import quote
from django.http import HttpResponse
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont
import uuid, os, segno

class JoinTableView(APIView):
    def post(self, request):
        table_id = request.data.get("table_id")
        firstname = (request.data.get("firstname") or "").strip()
        lastname = (request.data.get("lastname") or "").strip()
        nickname = (request.data.get("nickname") or "").strip()

        table = get_object_or_404(Table, id=table_id)

        has_host = Guest.objects.filter(
            table=table, is_host=True, is_billed=False, is_active=True, is_cancel=False
        ).exists()
        is_host = not has_host

        import uuid as _uuid
        session_token = str(_uuid.uuid4())

        if not nickname:
            alive_count = Guest.objects.filter(
                table=table, is_active=True, is_cancel=False, is_billed=False
            ).count()
            nickname = f"guest{alive_count + 1}"

        guest = Guest.objects.create(
            table=table,
            firstname=firstname,
            lastname=lastname,
            nickname=nickname,
            is_host=is_host,
            is_confirmed=is_host,
            is_active=True,
            is_cancel=False,
            session_token=session_token,
        )

        return Response({
            "guest": GuestSerializer(guest).data,
            "is_host": is_host,
            "session_token": session_token
        })
        
@api_view(['GET'])
@permission_classes([AllowAny])
def table_by_name(request, name):
    qs = Table.objects.all()
    restaurant_id = request.query_params.get("restaurant_id")
    if restaurant_id:
        qs = qs.filter(restaurant_id=restaurant_id)

    table = qs.filter(name__iexact=name).first()
    if not table:
        return Response({"error": "Table not found"}, status=404)

    return Response({
        "id": table.id,
        "name": table.name,
    })
        
class ConfirmGuestView(APIView):
    def post(self, request):
        guest_id = request.data.get("guest_id")
        host_token = request.data.get("host_token")

        host = get_object_or_404(Guest, session_token=host_token, is_host=True, is_billed=False, is_active=True, is_cancel=False)
        guest = get_object_or_404(Guest, id=guest_id, table=host.table, is_active=True, is_cancel=False)

        guest.is_confirmed = True
        guest.save()

        return Response({"status": "confirmed"})
    
class AddOrderItemView(APIView):
    def post(self, request):
        session_token = request.data.get("session_token")
        guest = get_object_or_404(Guest, session_token=session_token)

        if not guest.is_confirmed:
            return Response({"error": "Guest not confirmed by host."}, status=403)

        data = request.data.copy()
        data["guest"] = guest.id
        data["table"] = guest.table.id

        # 💥 Ánh xạ product_id -> product cho DRF hiểu
        if "product_id" in data:
            data["product"] = data["product_id"]

        serializer = OrderItemSerializer(data=data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=400)
    
class TableOrdersView(APIView):
    permission_classes = [AllowAny]
    def get(self, request, table_id):
        items = OrderItem.objects.filter(table_id=table_id, delete=False, is_billed=False).order_by('-created_at')
        serializer = OrderItemSerializer(items, many=True)
        return Response(serializer.data)
    
class TableInfoView(APIView):
    def get(self, request, table_id):
        table = get_object_or_404(Table, id=table_id)
        guests = Guest.objects.filter(table=table).order_by('joined_at')
        return Response({
            "table": TableSerializer(table).data,
            "guests": GuestSerializer(guests, many=True).data,
        }) 
        
class GuestsInTableView(APIView):
    def get(self, request, table_id):
        guests = Guest.objects.filter(table_id=table_id, is_billed=False, is_active=True, is_cancel=False).order_by('joined_at')
        serializer = GuestSerializer(guests, many=True)
        return Response(serializer.data)
    
class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

class RestaurantViewSet(viewsets.ModelViewSet):
    queryset = Restaurant.objects.all()
    serializer_class = RestaurantSerializer

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

class TableViewSet(viewsets.ModelViewSet):
    queryset = Table.objects.all()
    serializer_class = TableSerializer

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

class DiscountViewSet(viewsets.ModelViewSet):
    queryset = Discount.objects.all()
    serializer_class = DiscountSerializer

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user,
            updated_by=self.request.user
        )

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

class ClaimTableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, table_id):
        """
        Claim bàn cho user hiện tại. Nếu đã có người khác claim thì trả 409.
        Không tự unclaim khi đóng modal.
        """
        table = get_object_or_404(Table, id=table_id)
        claim = TableClaim.objects.select_related("user").filter(table=table).first()
        if claim and claim.user != request.user:
            return Response({
                "status": "locked_by_other",
                "locked_by": getattr(claim.user, "name", claim.user.username),
            }, status=409)

        TableClaim.objects.update_or_create(table=table, defaults={"user": request.user})
        return Response({"status": "claimed"})

class UnclaimTableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, table_id):
        """
        Không bắt buộc dùng trong luồng hiện tại.
        Cho phép người claim hoặc superuser giải phóng thủ công.
        """
        table = get_object_or_404(Table, id=table_id)
        claim = TableClaim.objects.filter(table=table).first()
        if not claim:
            return Response({"status": "noop"})
        if claim.user != request.user and not request.user.is_superuser:
            return Response({"error": "You cannot release a table claimed by another user."}, status=403)
        claim.delete()
        return Response({"status": "unclaimed"})

class ManageActiveTableOrdersView(APIView):
    # NEW: cần biết request.user để lọc theo claim
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Bàn có món chưa tính tiền
        tables_with_orders = OrderItem.objects.filter(is_billed=False, delete=False).values_list('table_id', flat=True)

        # Bàn có khách đang ngồi
        tables_with_guests = Guest.objects.filter(is_billed=False, is_active=True, is_cancel=False).values_list('table_id', flat=True)

        # Gộp cả hai loại bàn lại
        table_ids = set(list(tables_with_orders) + list(tables_with_guests))
        tables = Table.objects.filter(id__in=table_ids)

        # NEW: loại các bàn đã bị người khác claim
        others_claimed_ids = TableClaim.objects.exclude(user=request.user).values_list('table_id', flat=True)
        tables = tables.exclude(id__in=others_claimed_ids)

        data = []
        for table in tables:
            order_qs = OrderItem.objects.filter(table=table, is_billed=False, delete=False)
            serializer = OrderItemSerializer(order_qs, many=True)

            products = []
            total_price = 0.0
            pending_pos_count = 0

            for item in serializer.data:
                price_after_discount = float(item.get('price_after_discount') or item['price_gross'])
                price_gross = float(item['price_gross'])
                subtotal = price_after_discount * item['quantity']
                total_price += subtotal

                # NEW: xác định món chưa upload lên Dotykačka
                if (item.get('dotykacka_order_id') in (None, "") or not item.get('pos_action', False)):
                    pending_pos_count += 1

                products.append({
                    "product_name": item['product_name'],
                    "quantity": item['quantity'],
                    "price": price_gross,
                    "price_after_discount": price_after_discount,
                })

            data.append({
                "table_id": table.id,
                "table_name": table.name,
                "products": products,
                "total_price": round(total_price, 2),
                "guest_count": Guest.objects.filter(table=table, is_billed=False, is_active=True).count(),
                # NEW: để hiển thị badge ở nút View
                "pending_pos_count": pending_pos_count,
            })

        return Response(data)

class TableOrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, table_id):
        table = get_object_or_404(Table, id=table_id)

        # NEW: chặn xem nếu bị người khác claim
        claim = TableClaim.objects.select_related("user").filter(table=table).first()
        if claim and claim.user != request.user:
            return Response({
                "error": "Table is locked by another user.",
                "locked_by": getattr(claim.user, "name", claim.user.username),
            }, status=409)

        order_items = OrderItem.objects.filter(table=table, is_billed=False, delete=False)
        guests = Guest.objects.filter(table=table, is_billed=False, is_active=True, is_cancel=False)

        serializer = OrderItemSerializer(order_items, many=True)
        
        total_price = sum([
            (item.get('price_after_discount') or item['price_gross']) * item['quantity']
            for item in serializer.data
        ])
        
        try:
            tablebill = TableBill.objects.get(table=table, is_active=True)
            pos_order_id = tablebill.pos_order_id
        except TableBill.DoesNotExist:
            tablebill = None
            pos_order_id = None

        # NEW: (tuỳ dùng trong modal) tính pending_pos_count
        pending_pos_count = 0
        for item in serializer.data:
            if (item.get('dotykacka_order_id') in (None, "") or not item.get('pos_action', False)):
                pending_pos_count += 1

        return Response({
            "table_id": table.id,
            "table_name": table.name,
            "guest_count": guests.count(),
            "products": serializer.data,
            "total_price": round(total_price, 2),
            "tablebill": {
                "id": tablebill.id if tablebill else None,
                "pos_order_id": pos_order_id,
            },
            "pending_pos_count": pending_pos_count,  # optional cho UI nếu cần
        })
        
class OrderItemInformationView(APIView):
    def delete(self, request, pk):
        try:
            item = OrderItem.objects.get(pk=pk)
            item.delete = True  # Đánh dấu là đã xoá
            item.save()
            return Response(status=204)
        except OrderItem.DoesNotExist:
            return Response({"error": "Item not found"}, status=404)

class ApplyDiscountToTable(APIView):
    def post(self, request, table_id):
        discount_code = request.data.get("discount_code")
        guest_token = request.data.get("token")
        apply_to = request.data.get("apply_to", "entire_table")
        selected_ids = request.data.get("selected_guest_ids", [])

        try:
            discount = Discount.objects.get(name=discount_code, is_active=True, is_use=False)
        except Discount.DoesNotExist:
            return Response({"error": "Invalid or used discount code."}, status=400)

        try:
            table = Table.objects.get(id=table_id)
            guest = Guest.objects.get(session_token=guest_token)
        except (Table.DoesNotExist, Guest.DoesNotExist):
            return Response({"error": "Invalid table or guest"}, status=400)

        pending, created = PendingDiscount.objects.update_or_create(
            table=table,
            discount=discount,
            defaults={
                "applied_by": guest,
                "apply_to": apply_to,
            }
        )

        if apply_to == 'selected':
            pending.selected_guests.set(Guest.objects.filter(id__in=selected_ids))
        else:
            pending.selected_guests.clear()

        return Response({
            "discount_name": discount.name,
            "discount_value": discount.discount_value,
            "apply_to": apply_to,
        }, status=201 if created else 200)

class CloseTableBillView(APIView):
    def post(self, request, table_id):
        user = request.user
        table = get_object_or_404(Table, id=table_id)
        tablebill = get_object_or_404(TableBill, table=table, is_active=True)
        guest = get_object_or_404(Guest, table=table, is_confirmed=True, is_billed=False)

        # Cập nhật trạng thái bill
        tablebill.is_active = False
        tablebill.is_payment = True
        tablebill.updated_by = user
        tablebill.host = Guest.objects.filter(table=table, is_host=True).first()

        # Tính lại tổng tiền
        total_price = 0
        total_price_discount = 0

        items = OrderItem.objects.filter(table=table, delete=False)
        for item in items:
            price = float(item.price_gross)
            qty = item.quantity
            total_price += price * qty

            # Tính discount
            serializer = OrderItemSerializer(item)
            price_discounted = float(serializer.data.get("price_after_discount") or price)
            total_price_discount += price_discounted * qty

            item.is_billed = True
            item.save()

        tablebill.total_price = total_price
        tablebill.total_price_discount = round(total_price_discount, 2)
        tablebill.save()
        
        Guest.objects.filter(table=table).update(is_billed=True, is_host=False, is_active=False)

        # NEW: giải phóng claim khi đóng bill
        TableClaim.objects.filter(table=table).delete()

        return Response({
            "status": "closed",
            "total_price": total_price,
            "host_id": tablebill.host.id if tablebill.host else None
        })

class CancelOrderView(APIView):
    def post(self, request, table_id):
        try:
            table = Table.objects.get(id=table_id)

            # Cập nhật guest
            Guest.objects.filter(table=table).update(is_active=False, is_cancel=True)

            # Xoá order item (đánh dấu delete)
            OrderItem.objects.filter(table=table, is_billed=False).update(delete=True)

            # NEW: giải phóng claim khi huỷ
            TableClaim.objects.filter(table=table).delete()

            return Response({"status": "cancelled"})
        except Table.DoesNotExist:
            return Response({"error": "Table not found"}, status=404)
        except Exception as e:
            return Response({"error": str(e)}, status=500)

@api_view(['GET'])
def table_qr_by_id(request, table_id):
    table = get_object_or_404(Table, id=table_id)
    return _render_table_qr(table)

@api_view(['GET'])
def table_qr_by_name(request, name):
    table = Table.objects.filter(name__iexact=name).first()
    if not table:
        return Response({"error": "Table not found"}, status=404)
    return _render_table_qr(table)

def _render_table_qr(table):
    # ---- KÍCH THƯỚC IN ----
    TARGET_CM = 7.5
    PRINT_DPI = 300
    desired_px = int(TARGET_CM / 2.54 * PRINT_DPI)  # ≈885 px
    border = 4
    error_level = 'h'

    # ---- DỮ LIỆU ----
    name = (table.name or "").strip()
    url = f"https://jesshotel.eu/nemw/{quote(name)}"

    # ---- QR MATRIX (không chữ) ----
    qr = segno.make(url, error=error_level)
    base_w, _ = qr.symbol_size(scale=1, border=border)
    scale = max(1, round(desired_px / base_w))
    qr_w, qr_h = qr.symbol_size(scale=scale, border=border)

    # Canvas RGBA trong suốt (nếu muốn nền trắng thì đổi (255,255,255,0) -> (255,255,255,255))
    img = Image.new('RGBA', (qr_w, qr_h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    # Vẽ toàn bộ module (không chừa ô giữa, không ghi text)
    matrix = qr.matrix
    for r, row in enumerate(matrix):
        for c, val in enumerate(row):
            if not val:
                continue
            x = (c + border) * scale
            y = (r + border) * scale
            draw.rectangle((x, y, x + scale, y + scale), fill=(0, 0, 0, 255))

    # ---- XUẤT PNG ----
    buf = BytesIO()
    img.save(buf, format="PNG", dpi=(PRINT_DPI, PRINT_DPI))
    buf.seek(0)
    resp = HttpResponse(buf, content_type="image/png")
    resp['Content-Disposition'] = f'inline; filename="{slugify(name or "table")}_qr.png"'
    return resp
