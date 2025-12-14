# api/models/dotykacka_employee.py
from django.db import models

class DotykackaEmployee(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)  # _cloudId
    seller_id = models.BigIntegerField(null=True, blank=True)  # _sellerId
    access_level = models.CharField(max_length=50, null=True, blank=True)  # accessLevel
    barcode = models.CharField(max_length=50, null=True, blank=True)  # barcode
    deleted = models.BooleanField(default=False)  # deleted
    email = models.CharField(max_length=255, null=True, blank=True)  # email
    enabled = models.BooleanField(default=True)  # enabled
    hex_color = models.CharField(max_length=7, null=True, blank=True)  # hexColor
    employee_id = models.CharField(max_length=50, null=True, blank=True)  # id
    max_discount = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # maxDiscount
    modified_by = models.CharField(max_length=50, null=True, blank=True)  # modifiedBy
    name = models.CharField(max_length=255, null=True, blank=True)  # name
    phone = models.CharField(max_length=50, null=True, blank=True)  # phone
    require_pin_always = models.BooleanField(default=True)  # requirePinAlways
    stock_access_level = models.CharField(max_length=50, null=True, blank=True)  # stockAccessLevel
    tags = models.JSONField(default=list, null=True, blank=True)  # tags (array)
    version_date = models.DateTimeField(null=True, blank=True)  # versionDate

    def __str__(self):
        return self.name if self.name else str(self.employee_id)
    
    
# {
#     "_cloudId": "391545764",
#     "_sellerId": null,
#     "accessLevel": "-1",
#     "barcode": "",
#     "deleted": false,
#     "email": "",
#     "enabled": true,
#     "hexColor": "#83B600",
#     "id": "-1",
#     "maxDiscount": null,
#     "modifiedBy": "101544398811171",
#     "name": "Hung Szef",
#     "phone": "+48600280979",
#     "requirePinAlways": true,
#     "stockAccessLevel": "-1",
#     "tags": [],
#     "versionDate": "2022-12-11T16:40:42.449Z"
# },