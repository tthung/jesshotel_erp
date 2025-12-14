from django.db import models

class TableBill(models.Model):
    table = models.ForeignKey("nem.Table", on_delete=models.CASCADE)
    host = models.ForeignKey("nem.Guest", on_delete=models.SET_NULL, null=True, blank=True)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_price_discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    is_payment = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
    
    issue_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="issue_by_table_bill")
    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="created_by_table_bill")
    updated_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_by_table_bill")

    pos_order_id = models.BigIntegerField(null=True, blank=True, help_text="Dotykacka order id")
    
    pz24_session_id = models.CharField(max_length=255, null=True, blank=True, help_text="Przelewy24 session id")
    pz24_order_id = models.CharField(max_length=255, null=True, blank=True, help_text="Przelewy24 order id")

    def __str__(self):
        return f"Table Bill {self.table.name} - {self.created_at.strftime('%d/%m/%Y %H:%M:%S')}"