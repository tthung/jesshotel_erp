from django.db import models

class PendingDiscount(models.Model):
    table = models.ForeignKey("nem.Table", on_delete=models.CASCADE, related_name="pending_discounts")
    discount = models.ForeignKey("nem.Discount", on_delete=models.CASCADE)
    applied_by = models.ForeignKey("nem.Guest", on_delete=models.SET_NULL, null=True, blank=True)
    
    # Cách áp dụng mã
    APPLY_TO_CHOICES = (
        ('entire_table', 'Entire Table'),
        ('self', 'Only Self'),
        ('selected', 'Selected Guests'),
    )
    apply_to = models.CharField(max_length=20, choices=APPLY_TO_CHOICES, default='entire_table')
    
    selected_guests = models.ManyToManyField("nem.Guest", blank=True, related_name="discounted_guests")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.discount.name} for {self.table.name} ({self.apply_to})"