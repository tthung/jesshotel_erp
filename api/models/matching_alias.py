# matching_alias.py
from django.db import models
from decimal import Decimal

class ProductAlias(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)
    fingerprint = models.CharField(max_length=128, db_index=True)  # ví dụ: "coca_cola|x24|250ml"
    supplier_id = models.BigIntegerField(null=True, blank=True, db_index=True)  # tùy chọn
    dotykacka = models.ForeignKey("api.DotykackaProduct", on_delete=models.CASCADE, related_name="aliases")
    active = models.BooleanField(default=True)
    hits = models.IntegerField(default=0)

    # NEW: ghi nhớ tỷ lệ chuyển đổi (Quantity/Package) – 6 số lẻ
    default_pkg = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"))

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["cloud_id","fingerprint","supplier_id"], name="uniq_alias_fp"),
        ]
        indexes = [
            models.Index(fields=["cloud_id","fingerprint"]),
        ]
