from django.db import models

class OrderItem(models.Model):
    table = models.ForeignKey("nem.Table", on_delete=models.CASCADE)
    guest = models.ForeignKey("nem.Guest", on_delete=models.SET_NULL, null=True, blank=True)
    product = models.ForeignKey("api.DotykackaProduct", on_delete=models.SET_NULL, null=True, blank=True)
    quantity = models.PositiveIntegerField()
    price_net = models.DecimalField(max_digits=10, decimal_places=2)
    vat = models.DecimalField(max_digits=5, decimal_places=2)
    price_gross = models.DecimalField(max_digits=10, decimal_places=2)
    is_billed = models.BooleanField(default=False)  # True nếu đã xác nhận & in bill
    delete = models.BooleanField(default=False)
    note = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
    pos_action = models.BooleanField(default=False)
    
    dotykacka_order_id = models.BigIntegerField(null=True, blank=True)

    def __str__(self):
        return f"Order Item {self.product.name} - {self.quantity}"