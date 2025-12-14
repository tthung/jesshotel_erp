# fakturownia_warehouse_document.py
from django.db import models
from decimal import Decimal
from api.models.fakturownia_warehouse import FakturowniaWarehouse

class FakturowniaWarehouseDocument(models.Model):
    id = models.BigIntegerField(primary_key=True)
    kind = models.CharField(max_length=255, blank=True, null=True)
    supplier = models.BigIntegerField(blank=True, null=True)
    recipient = models.BigIntegerField(blank=True, null=True)
    description = models.TextField(blank=True, null=True)
    issue_date = models.DateField(blank=True, null=True)
    number = models.CharField(max_length=255, blank=True, null=True)
    warehouse = models.ForeignKey(FakturowniaWarehouse, on_delete=models.CASCADE, blank=True, null=True)
    updater_id = models.BigIntegerField(blank=True, null=True)
    creator_id = models.BigIntegerField(blank=True, null=True)
    deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(blank=True, null=True, db_index=True)
    updated_at = models.DateTimeField(blank=True, null=True, db_index=True)
    pattern = models.CharField(max_length=255, blank=True, null=True)
    pattern_nr = models.BigIntegerField(blank=True, null=True)
    pattern_nr_m = models.BigIntegerField(blank=True, null=True)
    pattern_nr_d = models.BigIntegerField(blank=True, null=True)
    issue_year = models.IntegerField(blank=True, null=True)
    external_id = models.CharField(max_length=255, blank=True, null=True)
    exchange_rate = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"))
    currency = models.CharField(max_length=255, blank=True, null=True)
    oid = models.CharField(max_length=255, blank=True, null=True)
    client_id = models.BigIntegerField(blank=True, null=True)
    expected_delivery_date = models.DateField(blank=True, null=True)
    recipient_ref = models.CharField(max_length=255, blank=True, null=True)
    warehouse_document_id = models.BigIntegerField(blank=True, null=True)
    seller_person = models.CharField(max_length=255, blank=True, null=True)
    buyer_person = models.CharField(max_length=255, blank=True, null=True)
    gave_person = models.CharField(max_length=255, blank=True, null=True)
    department_id = models.BigIntegerField(blank=True, null=True)
    lang = models.CharField(max_length=255, blank=True, null=True)
    department_name = models.CharField(max_length=255, blank=True, null=True)
    department_tax_no_kind = models.CharField(max_length=255, blank=True, null=True)
    department_tax_no = models.CharField(max_length=255, blank=True, null=True)
    department_bank_account = models.CharField(max_length=255, blank=True, null=True)
    client_company = models.BooleanField(default=False)
    client_title = models.CharField(max_length=255, blank=True, null=True)
    client_first_name = models.CharField(max_length=255, blank=True, null=True)
    client_last_name = models.CharField(max_length=255, blank=True, null=True)
    client_name = models.CharField(max_length=255, blank=True, null=True)
    client_tax_no_kind = models.CharField(max_length=255, blank=True, null=True)
    client_tax_no = models.CharField(max_length=255, blank=True, null=True)
    client_street = models.CharField(max_length=255, blank=True, null=True)
    client_post_code = models.CharField(max_length=255, blank=True, null=True)
    client_city = models.CharField(max_length=255, blank=True, null=True)
    client_bank_account = models.CharField(max_length=255, blank=True, null=True)
    client_bank = models.CharField(max_length=255, blank=True, null=True)
    client_country = models.CharField(max_length=255, blank=True, null=True)
    client_note = models.TextField(blank=True, null=True)
    client_email = models.CharField(max_length=255, blank=True, null=True)
    client_phone = models.CharField(max_length=255, blank=True, null=True)
    client_delivery_address = models.CharField(max_length=255, blank=True, null=True)
    client_use_delivery_address = models.BooleanField(default=False)
    exchange_currency = models.CharField(max_length=255, blank=True, null=True)
    exchange_kind = models.CharField(max_length=255, blank=True, null=True)
    exchange_currency_rate = models.DecimalField(max_digits=14, decimal_places=4, blank=True, null=True)
    exchange_date = models.DateField(blank=True, null=True)
    exchange_note = models.TextField(blank=True, null=True)
    price_net = models.DecimalField(max_digits=14, decimal_places=4, blank=True, null=True)
    price_gross = models.DecimalField(max_digits=14, decimal_places=4, blank=True, null=True)
    price_tax = models.DecimalField(max_digits=14, decimal_places=4, blank=True, null=True)
    calculating_strategy = models.JSONField(blank=True, null=True)

    # trạng thái sync (tuỳ chọn)
    synced = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["deleted"]),
            models.Index(fields=["number"]),
            models.Index(fields=["kind"]),
        ]

    def __str__(self):
        return self.number or str(self.id)
