from django.db import models

class FakturowniaInvoicePosition(models.Model):
    invoice = models.ForeignKey("api.FakturowniaInvoiceInformation", on_delete=models.CASCADE, related_name='positions')

    name = models.TextField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    price_net = models.FloatField(null=True, blank=True)
    quantity = models.FloatField(null=True, blank=True)
    total_price_gross = models.FloatField(null=True, blank=True)
    total_price_net = models.FloatField(null=True, blank=True)
    account_id = models.BigIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)
    additional_info = models.TextField(null=True, blank=True)
    quantity_unit = models.CharField(max_length=50, null=True, blank=True)
    tax = models.CharField(max_length=10, null=True, blank=True)
    price_gross = models.FloatField(null=True, blank=True)
    price_tax = models.FloatField(null=True, blank=True)
    total_price_tax = models.FloatField(null=True, blank=True)
    kind = models.CharField(max_length=50, null=True, blank=True)
    invoice_position_id = models.BigIntegerField(null=True, blank=True)
    product_id = models.BigIntegerField(null=True, blank=True)
    deleted = models.BooleanField(default=False)
    discount = models.FloatField(null=True, blank=True)
    discount_percent = models.FloatField(null=True, blank=True)
    tax2 = models.CharField(max_length=10, null=True, blank=True)
    exchange_rate = models.FloatField(null=True, blank=True)
    accounting_tax_kind = models.CharField(max_length=50, null=True, blank=True)
    code = models.CharField(max_length=100, null=True, blank=True)
    discount_net = models.FloatField(null=True, blank=True)
    lump_sum_tax = models.FloatField(null=True, blank=True)
    corrected_pos_kind = models.CharField(max_length=50, null=True, blank=True)
    gtu_code = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.quantity}x)"
