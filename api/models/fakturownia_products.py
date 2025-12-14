# fakturownia_products.py
from django.db import models
from decimal import Decimal
from api.models.enums import ProductKind

class FakturowniaProduct(models.Model):
    id = models.BigIntegerField(primary_key=True)  # PK từ API
    name = models.CharField(max_length=255, blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    # Giá/VAT
    price_net = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_gross = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    price_tax = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    tax = models.DecimalField(max_digits=7, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    currency = models.CharField(max_length=10, default="PLN", null=True, blank=True)
    purchase_price_net = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    purchase_price_gross = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    purchase_price_tax = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    purchase_tax = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)

    # Trạng thái & thuộc tính
    automatic_sales = models.BooleanField(default=False, null=True, blank=True)
    limited = models.BooleanField(default=False, null=True, blank=True)
    disabled = models.BooleanField(default=False, null=True, blank=True)
    deleted = models.BooleanField(default=False, null=True, blank=True)
    ecommerce = models.BooleanField(default=False, null=True, blank=True)

    # Tồn kho & khối lượng/size
    warehouse_quantity = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"), null=True, blank=True)
    stock_level = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"), null=True, blank=True)
    weight = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    weight_unit = models.CharField(max_length=50, blank=True, null=True)
    size_height = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    size_width = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    size = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    size_unit = models.CharField(max_length=50, blank=True, null=True)

    # Khác
    created_at = models.DateTimeField(blank=True, null=True, db_index=True)
    updated_at = models.DateTimeField(blank=True, null=True, db_index=True)
    available_from = models.DateTimeField(blank=True, null=True)
    available_to = models.DateTimeField(blank=True, null=True)
    payment_callback = models.URLField(blank=True, null=True)
    payment_url_ok = models.URLField(blank=True, null=True)
    payment_url_error = models.URLField(blank=True, null=True)
    token = models.CharField(max_length=255, blank=True, null=True)
    quantity = models.DecimalField(max_digits=18, decimal_places=6, blank=True, null=True)
    quantity_unit = models.CharField(max_length=50, blank=True, null=True)
    form_fields_horizontal = models.BooleanField(default=True, null=True, blank=True)
    form_fields = models.JSONField(blank=True, default=dict, null=True)
    form_name = models.CharField(max_length=255, blank=True, null=True)
    form_description = models.TextField(blank=True, null=True)
    quantity_sold_outside = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"), null=True, blank=True)
    form_kind = models.CharField(max_length=50, choices=[('default', 'Default'), ('custom', 'Custom')], default='default', null=True, blank=True)
    form_template = models.CharField(max_length=255, blank=True, null=True)
    period = models.CharField(max_length=255, blank=True, null=True)
    show_elastic_price = models.BooleanField(default=False, blank=True, null=True)
    elastic_price_details = models.JSONField(blank=True, null=True)
    elastic_price = models.BooleanField(default=False, null=True, blank=True)
    elastic_price_date_trigger = models.DateTimeField(blank=True, null=True)
    iid = models.BigIntegerField(blank=True, null=True)
    next_product_id = models.BigIntegerField(blank=True, null=True)
    quantity_sold_in_invoices = models.DecimalField(max_digits=18, decimal_places=6, default=Decimal("0"), null=True, blank=True)
    code = models.CharField(max_length=255, blank=True, null=True)
    use_formula = models.BooleanField(default=False, null=True, blank=True)
    formula = models.JSONField(blank=True, default=dict, null=True)
    formula_test_field = models.CharField(max_length=255, blank=True, null=True)
    sync = models.BooleanField(default=False, null=True, blank=True)
    category_id = models.BigIntegerField(blank=True, null=True)
    kind = models.CharField(max_length=50, choices=ProductKind.choices, default=ProductKind.BUY, null=True, blank=True)
    package = models.BooleanField(default=False, null=True, blank=True)
    package_product_ids = models.JSONField(blank=True, default=list, null=True)
    department_id = models.BigIntegerField(blank=True, null=True)
    use_product_warehouses = models.BooleanField(default=False, null=True, blank=True)
    service = models.BooleanField(default=False, null=True, blank=True)
    use_quantity_discount = models.BooleanField(default=False, null=True, blank=True)
    quantity_discount_details = models.JSONField(blank=True, default=dict, null=True)
    price_net_on_payment = models.BooleanField(default=False, null=True, blank=True)
    warehouse_numbers_updated_at = models.DateTimeField(blank=True, null=True)
    ean_code = models.CharField(max_length=255, blank=True, null=True)
    auto_payment_department_id = models.BigIntegerField(blank=True, null=True)
    attachments_count = models.IntegerField(blank=True, null=True)
    image_url = models.URLField(blank=True, null=True)
    tax2 = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    purchase_tax2 = models.DecimalField(max_digits=14, decimal_places=4, default=Decimal("0"), null=True, blank=True)
    supplier_code = models.CharField(max_length=255, blank=True, null=True)
    package_products_details = models.JSONField(blank=True, default=dict, null=True)
    siteor_disabled = models.BooleanField(default=False, null=True, blank=True)
    use_moss = models.BooleanField(default=False, null=True, blank=True)
    subscription_id = models.BigIntegerField(blank=True, null=True)
    accounting_id = models.BigIntegerField(blank=True, null=True)
    status = models.CharField(max_length=255, blank=True, null=True)
    restricted_to_warehouses = models.BooleanField(default=False, null=True, blank=True)
    gtu_codes = models.JSONField(default=list, null=True, blank=True)
    tag_list = models.JSONField(default=list, null=True, blank=True)
    gtu_code = models.CharField(max_length=255, blank=True, null=True)
    electronic_service = models.BooleanField(default=False, null=True, blank=True)
    is_delivery = models.BooleanField(default=False, null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["deleted"]),
            models.Index(fields=["name"]),
        ]

    def __str__(self):
        return self.name or str(self.id)
    