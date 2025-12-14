# links_warehouse.py
from django.db import models

class WarehouseLink(models.Model):
    dotykacka = models.ForeignKey(
        "api.DotykackaWarehouse",
        on_delete=models.CASCADE,
        related_name="link_to_fakturownia",
    )
    fakturownia = models.ForeignKey(
        "api.FakturowniaWarehouse",
        on_delete=models.CASCADE,
        related_name="link_to_dotykacka",
    )
    active = models.BooleanField(default=True)
    source = models.CharField(max_length=32, default="manual")  # manual|sync
    reason = models.CharField(max_length=255, blank=True, null=True)
    dot_etag = models.CharField(max_length=128, blank=True, null=True)
    fak_etag = models.CharField(max_length=128, blank=True, null=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="created_warehouse_links")
    updated_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="updated_warehouse_links")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["dotykacka", "fakturownia"], name="uniq_wh_link_pair")
        ]
        indexes = [
            models.Index(fields=["active"]),
            models.Index(fields=["dotykacka"]),
            models.Index(fields=["fakturownia"]),
        ]

class ProductLink(models.Model):
    dotykacka = models.ForeignKey(
        "api.DotykackaProduct",
        on_delete=models.CASCADE,
        related_name="link_to_fakturownia",
    )
    fakturownia = models.ForeignKey(
        "api.FakturowniaProduct",
        on_delete=models.CASCADE,
        related_name="link_to_dotykacka",
    )
    active = models.BooleanField(default=True)
    source = models.CharField(max_length=32, default="manual")
    reason = models.CharField(max_length=255, blank=True, null=True)
    dot_etag = models.CharField(max_length=128, blank=True, null=True)
    fak_etag = models.CharField(max_length=128, blank=True, null=True)
    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="created_product_links")
    updated_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="updated_product_links")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["dotykacka", "fakturownia"], name="uniq_product_link_pair")
        ]
        indexes = [
            models.Index(fields=["active"]),
            models.Index(fields=["dotykacka"]),
            models.Index(fields=["fakturownia"]),
        ]