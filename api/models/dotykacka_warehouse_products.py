# dotykacka_warehouse_products.py
from django.db import models
from decimal import Decimal
from api.models.dotykacka_products import DotykackaProduct
from api.models.dotykacka_warehouses import DotykackaWarehouse

class DotykackaWarehouseProduct(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)      # _cloudId
    warehouse = models.ForeignKey(DotykackaWarehouse, on_delete=models.SET_NULL, null=True, blank=True)
    product = models.ForeignKey(DotykackaProduct, on_delete=models.SET_NULL, null=True, blank=True)

    purchase_price_without_vat = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    stock_quantity_status = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"), null=True, blank=True)
    stock_status_version_date = models.DateTimeField(null=True, blank=True)  # stockStatusVersionDate

    last_recalculated_at = models.DateTimeField(null=True, blank=True)
    recalc_source = models.CharField(max_length=32, null=True, blank=True)   # 'ledger' | 'api' | ...

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["cloud_id", "warehouse", "product"],
                name="uniq_warehouse_product_by_cloud"
            )
        ]
        indexes = [
            models.Index(fields=["cloud_id"]),
            models.Index(fields=["warehouse"]),
            models.Index(fields=["product"]),
            models.Index(fields=["stock_status_version_date"]),
        ]

    def __str__(self):
        return f"{self.warehouse_id}:{self.product_id} ({self.stock_quantity_status})"
