# matching.py

from django.db import models
from decimal import Decimal

class DocumentLineSelection(models.Model):
    STATUS_CHOICES = [("selected", "Selected"), ("synced", "Synced")]
    
    warehouse_document = models.ForeignKey("api.FakturowniaWarehouseDocument", on_delete=models.CASCADE, db_index=True)
    action = models.OneToOneField("api.FakturowniaWarehouseAction", on_delete=models.CASCADE, related_name="selection")
    dotykacka_product = models.ForeignKey("api.DotykackaProduct", on_delete=models.PROTECT, related_name="manual_selections")
    quantity = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"))
    unit_price_net_doty   = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"))
    unit_price_gross_doty = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"))
    vat_override = models.DecimalField(max_digits=7, decimal_places=4, null=True, blank=True)
    note = models.CharField(max_length=255, null=True, blank=True)

    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="selected", db_index=True)

    doty_target_resource = models.CharField(max_length=64, null=True, blank=True)  # 'stockup'
    doty_target_id = models.CharField(max_length=128, null=True, blank=True)
    synced_at = models.DateTimeField(null=True, blank=True)

    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="created_document_line_selections")
    updated_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_document_line_selections")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["warehouse_document", "status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        return f"Sel act={self.action_id} -> doty={self.dotykacka_product_id} qty={self.quantity}"
