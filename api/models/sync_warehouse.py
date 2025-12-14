# sync_warehouse.py
from django.db import models
from django.db.models import Q

class SyncSystem(models.TextChoices):
    DOTYKACKA = "dotykacka", "Dotykačka"
    FAKTUROWNIA = "fakturownia", "Fakturownia"

class SyncEntity(models.TextChoices):
    WAREHOUSE = "warehouse", "Warehouse"
    PRODUCT = "product", "Product"
    WAREHOUSE_PRODUCT = "warehouse_product", "Warehouse product"
    DOCUMENT = "document", "Document"
    ORDER = "order", "Order"
    ORDER_ITEM = "order_item", "Order item"

class SyncState(models.Model):
    system = models.CharField(max_length=32, choices=SyncSystem.choices)
    entity = models.CharField(max_length=64, choices=SyncEntity.choices)

    cloud_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    warehouse_id = models.BigIntegerField(null=True, blank=True, db_index=True)

    last_version_date = models.DateTimeField(null=True, blank=True)
    last_updated_at   = models.DateTimeField(null=True, blank=True)
    last_etag         = models.CharField(max_length=128, blank=True, null=True)

    note = models.CharField(max_length=255, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        scope = f"cloud={self.cloud_id}" if self.cloud_id is not None else "cloud=?"
        wh = f", wh={self.warehouse_id}" if self.warehouse_id is not None else ""
        return f"{self.system}:{self.entity} [{scope}{wh}]"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["system", "entity", "cloud_id", "warehouse_id"],
                condition=Q(warehouse_id__isnull=True),
                name="uniq_syncstate_scope_wh_null",
            ),
            models.UniqueConstraint(
                fields=["system", "entity", "cloud_id", "warehouse_id"],
                condition=Q(warehouse_id__isnull=False),
                name="uniq_syncstate_scope_wh_not_null",
            ),
            models.CheckConstraint(
                check=Q(system=SyncSystem.FAKTUROWNIA) | Q(cloud_id__isnull=False),
                name="syncstate_cloud_required_for_dotykacka",
            ),
        ]
        indexes = [
            models.Index(fields=["system", "entity"], name="syncstate_sys_ent_idx"),
            models.Index(fields=["system", "entity", "cloud_id"], name="syncstate_sys_ent_cloud_idx"),
            models.Index(fields=["updated_at"], name="syncstate_updated_at_idx"),
        ]
        ordering = ["system", "entity", "cloud_id", "warehouse_id"]

class SyncLog(models.Model):
    system = models.CharField(max_length=32, choices=SyncSystem.choices)
    entity = models.CharField(max_length=64, choices=SyncEntity.choices)
    cloud_id = models.BigIntegerField(null=True, blank=True)
    warehouse_id = models.BigIntegerField(null=True, blank=True)

    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    ok = models.BooleanField(default=True)
    message = models.TextField(blank=True, null=True)

    created_count = models.IntegerField(default=0)
    updated_count = models.IntegerField(default=0)
    skipped_count = models.IntegerField(default=0)
    error_count = models.IntegerField(default=0)

    new_version_date = models.DateTimeField(null=True, blank=True)
    new_updated_at   = models.DateTimeField(null=True, blank=True)
    new_etag         = models.CharField(max_length=128, blank=True, null=True)

    @property
    def duration_seconds(self):
        if self.started_at and self.finished_at:
            return (self.finished_at - self.started_at).total_seconds()
        return None

    def __str__(self) -> str:
        scope = f"cloud={self.cloud_id}" if self.cloud_id is not None else "cloud=?"
        wh = f", wh={self.warehouse_id}" if self.warehouse_id is not None else ""
        status = "OK" if self.ok else "FAIL"
        return f"[{status}] {self.system}:{self.entity} [{scope}{wh}] @ {self.started_at:%Y-%m-%d %H:%M:%S}"

    class Meta:
        indexes = [
            models.Index(fields=["system", "entity", "started_at"], name="synclog_sys_ent_started_idx"),
            models.Index(fields=["ok"], name="synclog_ok_idx"),
        ]
        ordering = ["-started_at"]