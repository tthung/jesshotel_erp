# fakturownia_warehouse_action.py
from django.db import models
from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db.models import Q
from api.models.fakturownia_warehouse_document import FakturowniaWarehouseDocument
from api.models.fakturownia_products import FakturowniaProduct
from api.models.fakturownia_warehouse import FakturowniaWarehouse
from api.models.enums import WarehouseActionKind

class FakturowniaWarehouseAction(models.Model):
    id = models.BigIntegerField(primary_key=True)  # ID action (API)
    kind = models.CharField(max_length=10, choices=WarehouseActionKind.choices, null=True, blank=True)
    description = models.TextField(null=True, blank=True)

    warehouse_document = models.ForeignKey(FakturowniaWarehouseDocument, on_delete=models.CASCADE, null=True, blank=True)
    product = models.ForeignKey(FakturowniaProduct, on_delete=models.SET_NULL, null=True, blank=True)
    warehouse = models.ForeignKey(FakturowniaWarehouse, on_delete=models.SET_NULL, null=True, blank=True)
    warehouse2_id = models.BigIntegerField(null=True, blank=True)

    # Hàng hoá
    quantity = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True, default=Decimal("0"))
    quantity_unit = models.CharField(max_length=50, null=True, blank=True)

    # Giá trị
    price_net = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    price_gross = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    price_tax = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    total_price_net = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    total_price_gross = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    total_price_tax = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    tax = models.DecimalField(max_digits=7, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    purchase_price_net = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))
    purchase_price_gross = models.DecimalField(max_digits=14, decimal_places=4, null=True, blank=True, default=Decimal("0"))

    # Dấu hướng (nếu API trả): -1 / 1
    sign = models.IntegerField(null=True, blank=True)

    # Khác
    product_name = models.CharField(max_length=255, null=True, blank=True)
    currency = models.CharField(max_length=10, default="PLN", null=True, blank=True)
    left_quantity = models.DecimalField(max_digits=18, decimal_places=6, null=True, blank=True, default=Decimal("0"))
    created_at = models.DateTimeField(null=True, blank=True, db_index=True)
    updated_at = models.DateTimeField(null=True, blank=True, db_index=True)
    deleted = models.BooleanField(default=False)

    row_no = models.PositiveIntegerField(validators=[MinValueValidator(1)], null=True, blank=True)

    class Meta:
        constraints = [
            # sign chỉ nhận -1/1 hoặc null
            models.CheckConstraint(
                check=Q(sign__in=[-1, 1]) | Q(sign__isnull=True),
                name="fwa_sign_in_universe"
            ),
            # Mỗi chứng từ không trùng số dòng
            models.UniqueConstraint(
                fields=["warehouse_document", "row_no"],
                name="uniq_doc_row"
            )
        ]
        indexes = [
            models.Index(fields=["warehouse"]),
            models.Index(fields=["product"]),
            models.Index(fields=["kind"]),
            models.Index(fields=["deleted"]),
        ]

    def __str__(self):
        return f"{self.kind} {self.product_name} ({self.quantity})"
