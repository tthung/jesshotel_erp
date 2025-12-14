# dotykacka_warehouses.py
from django.db import models

class DotykackaWarehouse(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)           # _cloudId
    warehouse_id = models.BigIntegerField(primary_key=True)     # id (Dotykačka)
    barcode = models.CharField(max_length=255, null=True, blank=True)
    deleted = models.BooleanField(default=False, null=True, blank=True)
    enabled = models.BooleanField(default=True, null=True, blank=True)
    hex_color = models.CharField(max_length=7, null=True, blank=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    version_date = models.DateTimeField(null=True, blank=True) # versionDate

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["cloud_id", "warehouse_id"],
                name="uniq_dotykacka_wh_cloud_warehouse"
            )
        ]
        indexes = [
            models.Index(fields=["cloud_id", "version_date"]),
            models.Index(fields=["deleted"]),
            models.Index(fields=["enabled"]),
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return self.name or f"{self.warehouse_id}"
