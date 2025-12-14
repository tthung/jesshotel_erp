# api/models/purchase_request.py
from django.db import models
from django.conf import settings
from decimal import Decimal
from api.models.fakturownia_products import FakturowniaProduct
from api.models.fakturownia_warehouse import FakturowniaWarehouse
from api.models.fakturownia_warehouse_document import FakturowniaWarehouseDocument
from api.models.fakturownia_invoice import FakturowniaInvoice  # dùng lại if needed
from api.models.fakturownia_client import FakturowniaClient

class PurchaseRequest(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    # Header
    supplier = models.ForeignKey("api.FakturowniaClient", on_delete=models.PROTECT, related_name="supplier_purchase_requests")
    request_date = models.DateField(auto_now_add=True)
    note = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True)

    # Optional: nơi nhập kho dự kiến (nếu muốn)
    target_warehouse = models.ForeignKey("api.FakturowniaWarehouse", on_delete=models.SET_NULL, null=True, blank=True, related_name="target_purchase_requests")

    # Audit
    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="pr_created")
    approved_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="pr_approved")
    approved_at = models.DateTimeField(null=True, blank=True)

    # Link tham chiếu sang document thực tế (sau này nếu sync)
    fakturownia_document = models.ForeignKey("api.FakturowniaWarehouseDocument", on_delete=models.SET_NULL, null=True, blank=True, related_name="fakturownia_documents")

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    def __str__(self):
        return f"PR#{self.id} - {self.supplier.name if self.supplier else ''} - {self.get_status_display()}"


class PurchaseRequestItem(models.Model):
    pr = models.ForeignKey("api.PurchaseRequest", on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("api.FakturowniaProduct", on_delete=models.PROTECT, related_name="purchase_request_items")
    product_name = models.CharField(max_length=255, blank=True, default="")  # lưu tên phòng khi product đổi
    quantity = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"))
    unit = models.CharField(max_length=50, blank=True, default="")
    note = models.CharField(max_length=255, blank=True, default="")

    # Optional giá tham chiếu (không bắt buộc)
    last_price_net = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"))
    vat = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("0"))
    last_price_gross = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"))

    row_no = models.PositiveIntegerField(default=1, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["row_no", "id"]

    def __str__(self):
        return f"{self.product_name or (self.product.name if self.product else '')} x {self.quantity}"