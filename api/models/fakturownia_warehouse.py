# fakturownia_warehouse.py
from django.db import models

class FakturowniaWarehouse(models.Model):
    id = models.BigIntegerField(primary_key=True)
    name = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    account_id = models.BigIntegerField(blank=True, null=True)
    updater_id = models.BigIntegerField(blank=True, null=True)
    creator_id = models.BigIntegerField(blank=True, null=True)
    kind = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(blank=True, null=True, db_index=True)
    updated_at = models.DateTimeField(blank=True, null=True, db_index=True)
    deleted = models.BooleanField(default=False, null=True, blank=True)
    active = models.BooleanField(default=True, null=True, blank=True)
    use_product_warehouse_cache = models.BooleanField(default=True, null=True, blank=True)
    siteor_shop_id = models.BigIntegerField(blank=True, null=True)

    class Meta:
        indexes = [
            models.Index(fields=["deleted"]),
            models.Index(fields=["active"]),
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return self.name or str(self.id)
