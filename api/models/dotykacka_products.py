# dotykacka_products.py
from django.db import models
from decimal import Decimal
from api.models.dotykacka_categories import DotykackaCategory
from api.models.enums import StockOverdraft

class DotykackaProduct(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)        # _cloudId
    product_id = models.BigIntegerField(primary_key=True)  # id
    category = models.ForeignKey(DotykackaCategory, on_delete=models.SET_NULL, null=True, blank=True)

    # Booleans: không dùng null để tránh 3 trạng thái
    deleted = models.BooleanField(default=False, null=True, blank=True)
    display = models.BooleanField(default=True, null=True, blank=True)
    discount_permitted = models.BooleanField(default=False, null=True, blank=True)
    on_sale = models.BooleanField(default=False, null=True, blank=True)
    requires_price_entry = models.BooleanField(default=False, null=True, blank=True)
    stock_deduct = models.BooleanField(default=True, null=True, blank=True)

    # Thông tin chung
    alternative_name = models.CharField(max_length=255, null=True, blank=True)
    created = models.DateTimeField(null=True, blank=True)
    currency = models.CharField(max_length=10, default="PLN", null=True, blank=True)
    delivery_note_ids = models.JSONField(default=list, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    ean = models.JSONField(default=list, null=True, blank=True)
    external_id = models.CharField(max_length=255, null=True, blank=True)
    features = models.JSONField(default=list, null=True, blank=True)
    flags = models.IntegerField(default=0, null=True, blank=True)
    hex_color = models.CharField(max_length=7, null=True, blank=True)
    margin = models.CharField(max_length=50, null=True, blank=True)
    margin_min = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    modified_by = models.CharField(max_length=50, null=True, blank=True)
    name = models.CharField(max_length=255, null=True, blank=True)
    image_url = models.URLField(null=True, blank=True)
    notes = models.JSONField(default=list, null=True, blank=True)
    package_item = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    packaging = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    packaging_measurement = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    packaging_price_with_vat = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    plu = models.JSONField(default=list, null=True, blank=True)
    points = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    preparation_duration = models.IntegerField(null=True, blank=True)

    # Giá/VAT
    discount_percent = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_in_points = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_with_vat = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_with_vatB = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_with_vatC = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_with_vatD = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_with_vatE = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_without_vat = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    purchase_price_without_vat = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    vat = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("0"), null=True, blank=True)

    # Dịch & tags
    tags = models.JSONField(default=list, null=True, blank=True)
    translated_description = models.JSONField(default=dict, null=True, blank=True)  # map
    translated_name = models.JSONField(default=dict, null=True, blank=True)         # map

    # Liên quan khác
    default_course_id = models.BigIntegerField(null=True, blank=True)
    eet_subject_id = models.BigIntegerField(null=True, blank=True)
    supplier_id = models.BigIntegerField(null=True, blank=True)
    unit = models.CharField(max_length=50, null=True, blank=True)
    unit_measurement = models.CharField(max_length=50, null=True, blank=True)
    stock_overdraft = models.CharField(max_length=20, choices=StockOverdraft.choices, null=True, blank=True)
    subtitle = models.CharField(max_length=255, null=True, blank=True)
    supplier_product_code = models.CharField(max_length=255, null=True, blank=True)
    version_date = models.DateTimeField(null=True, blank=True)           # versionDate
    allergens = models.JSONField(default=list, null=True, blank=True)
    
    sort_order = models.BigIntegerField(null=True, blank=True)  # sortOrder

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["cloud_id", "product_id"],
                name="uniq_dotykacka_product_cloud_product"
            )
        ]
        indexes = [
            models.Index(fields=["cloud_id"]),
            models.Index(fields=["deleted"]),
            models.Index(fields=["version_date"]),
            models.Index(fields=["category"]),
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return self.name or str(self.product_id)
