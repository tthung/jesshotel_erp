# nem/models.py
from django.db import models

class Guest(models.Model):
    table = models.ForeignKey("nem.Table", on_delete=models.CASCADE)
    firstname = models.CharField(max_length=50)
    lastname = models.CharField(max_length=50)
    nickname = models.CharField(max_length=50, blank=True, default="")

    is_host = models.BooleanField(default=False)
    is_confirmed = models.BooleanField(default=False)
    is_billed = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_cancel = models.BooleanField(default=False)
    session_token = models.CharField(max_length=100, unique=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    dotykacka_order_id = models.BigIntegerField(null=True, blank=True)

    def display_name(self):
        base = (self.nickname or "").strip()
        if base:
            return base
        full = (f"{self.firstname} {self.lastname}").strip()
        return full or "Guest"

    def __str__(self):
        return self.display_name()
