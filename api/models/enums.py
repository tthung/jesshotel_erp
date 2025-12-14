# enums.py
from django.db import models

class StockOverdraft(models.TextChoices):
    ENABLE = "ENABLE", "Enable"
    DISABLE = "DISABLE", "Disable"
    WARN = "WARN", "Warn"

class ProductKind(models.TextChoices):
    BUY = "buy", "Buy"
    SELL = "sell", "Sell"

class WarehouseActionKind(models.TextChoices):
    MM_PLUS = "mm+", "Internal move in"
    MM_MINUS = "mm-", "Internal move out"
    PZ = "pz", "Inbound (receipt)"
    WZ = "wz", "Outbound (issue)"
