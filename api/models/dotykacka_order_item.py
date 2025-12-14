# api/models/dotykacka_order_item.py

from django.db import models

class DotykackaOrderItem(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)  # _cloudId
    branch_id = models.BigIntegerField(null=True, blank=True)  # _branchId
    category_id = models.BigIntegerField(null=True, blank=True)  # _categoryId
    course_id = models.BigIntegerField(null=True, blank=True)  # _courseId
    customer_id = models.BigIntegerField(null=True, blank=True)  # _customerId
    eet_subject_id = models.BigIntegerField(null=True, blank=True)  # _eetSubjectId
    employee_id = models.BigIntegerField(null=True, blank=True)  # _employeeId
    order_id = models.BigIntegerField(null=True, blank=True)  # _orderId
    product_id = models.BigIntegerField(null=True, blank=True)  # _productId
    related_order_item_id = models.BigIntegerField(null=True, blank=True)  # _relatedOrderItemId
    seller_id = models.BigIntegerField(null=True, blank=True)  # _sellerId
    alternative_name = models.CharField(max_length=255, null=True, blank=True)  # alternativeName
    billed_unit_price_with_vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # billedUnitPriceWithVat
    billed_unit_price_without_vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # billedUnitPriceWithoutVat
    canceled_date = models.DateTimeField(null=True, blank=True)  # canceledDate
    completed = models.DateTimeField(null=True, blank=True)  # completed
    created = models.DateTimeField(null=True, blank=True)  # created
    currency = models.CharField(max_length=50, null=True, blank=True)  # currency
    discount_percent = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # discountPercent
    discount_permitted = models.BooleanField(default=False)  # discountPermitted
    ean = models.CharField(max_length=50, null=True, blank=True)  # ean
    flags = models.CharField(max_length=50, null=True, blank=True)  # flags
    id = models.BigIntegerField(primary_key=True)  # id
    name = models.CharField(max_length=255, null=True, blank=True)  # name
    note = models.CharField(max_length=5000, null=True, blank=True)  # note
    on_sale = models.BooleanField(default=False)  # onSale
    packaging = models.CharField(max_length=50, null=True, blank=True)  # packaging
    parked = models.BooleanField(default=False)  # parked
    points = models.CharField(max_length=50, null=True, blank=True)  # points
    preparation_duration = models.CharField(max_length=50, null=True, blank=True)  # preparationDuration
    quantity = models.CharField(max_length=50, null=True, blank=True)  # quantity
    stock_deduct = models.BooleanField(default=False)  # stockDeduct
    subtitle = models.CharField(max_length=255, null=True, blank=True)  # subtitle
    tags = models.JSONField(default=list, null=True, blank=True)  # tags (array)
    total_price_with_vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # totalPriceWithVat
    total_price_without_vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # totalPriceWithoutVat
    unit = models.CharField(max_length=50, null=True, blank=True)  # unit
    unit_price_with_vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # unitPriceWithVat
    unit_price_without_vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # unitPriceWithoutVat
    unit_purchase_price = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # unitPurchasePrice
    updated = models.DateTimeField(null=True, blank=True)  # updated
    vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # vat
    version_date = models.DateTimeField(null=True, blank=True)  # versionDate
    order_item_customizations = models.JSONField(default=list, null=True, blank=True)  # orderItemCustomizations (array)
    
    def __str__(self):
        return self.name if self.name else str(self.id)

# {
#     "_branchId": "143506730",
#     "_categoryId": "-201",
#     "_cloudId": "391545764",
#     "_courseId": null,
#     "_customerId": null,
#     "_eetSubjectId": null,
#     "_employeeId": "0",
#     "_orderId": "2224747469551583",
#     "_productId": "-401",
#     "_relatedOrderItemId": null,
#     "_sellerId": null,
#     "alternativeName": null,
#     "billedUnitPriceWithVat": "1.7",
#     "billedUnitPriceWithoutVat": "1.62",
#     "canceledDate": null,
#     "completed": "2022-06-10T12:23:59.377Z",
#     "created": "2022-06-10T12:23:32.412Z",
#     "currency": "PLN",
#     "discountPercent": "10",
#     "discountPermitted": true,
#     "ean": null,
#     "flags": "0",
#     "id": "1017513767024607",
#     "name": "Coca-Cola",
#     "note": null,
#     "onSale": false,
#     "packaging": "1",
#     "parked": false,
#     "points": "0",
#     "preparationDuration": null,
#     "quantity": "1",
#     "stockDeduct": true,
#     "subtitle": null,
#     "tags": [
#         "sample-product"
#     ],
#     "totalPriceWithVat": "1.7",
#     "totalPriceWithoutVat": "1.62",
#     "unit": "Piece",
#     "unitPriceWithVat": "1.89",
#     "unitPriceWithoutVat": "1.8",
#     "unitPurchasePrice": "0.567",
#     "updated": "2022-06-10T12:23:32.413Z",
#     "vat": "1.05",
#     "versionDate": "2022-06-10T12:23:59.658Z",
#     "orderItemCustomizations": []
# },
# {
#     "_branchId": "143506730",
#     "_categoryId": "-202",
#     "_cloudId": "391545764",
#     "_courseId": null,
#     "_customerId": null,
#     "_eetSubjectId": null,
#     "_employeeId": "0",
#     "_orderId": "3220282234057736",
#     "_productId": "-402",
#     "_relatedOrderItemId": null,
#     "_sellerId": null,
#     "alternativeName": null,
#     "billedUnitPriceWithVat": "24.99",
#     "billedUnitPriceWithoutVat": "23.14",
#     "canceledDate": "2022-06-10T12:29:24.027Z",
#     "completed": null,
#     "created": "2022-06-10T12:07:19.129Z",
#     "currency": "PLN",
#     "discountPercent": "0",
#     "discountPermitted": true,
#     "ean": null,
#     "flags": "0",
#     "id": "2165846288053256",
#     "name": "Schabowy z ziemniakami",
#     "note": null,
#     "onSale": false,
#     "packaging": "1",
#     "parked": true,
#     "points": "0",
#     "preparationDuration": null,
#     "quantity": "1",
#     "stockDeduct": true,
#     "subtitle": null,
#     "tags": [
#         "sample-product"
#     ],
#     "totalPriceWithVat": "24.99",
#     "totalPriceWithoutVat": "23.14",
#     "unit": "Piece",
#     "unitPriceWithVat": "24.99",
#     "unitPriceWithoutVat": "23.13888888888889",
#     "unitPurchasePrice": "7.497",
#     "updated": "2022-06-10T12:07:19.13Z",
#     "vat": "1.08",
#     "versionDate": "2022-06-10T12:29:24.042Z",
#     "orderItemCustomizations": []
# }