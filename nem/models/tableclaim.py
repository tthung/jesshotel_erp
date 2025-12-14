# nem/models/tableclaim.py
from django.db import models

class TableClaim(models.Model):
    table = models.OneToOneField("nem.Table", on_delete=models.CASCADE, primary_key=True, related_name="active_claim")
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE, related_name="claimed_tables")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.table.name} → {self.user.username}"
