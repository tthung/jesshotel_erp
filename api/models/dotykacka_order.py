# api/models/dotykacka_order.py
from django.db import models

class DotykackaOrder(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)  # _cloudId
    branch_id = models.BigIntegerField(null=True, blank=True)  # _branchId
    seller_id = models.BigIntegerField(null=True, blank=True)  # _sellerId
    course_id = models.BigIntegerField(null=True, blank=True)  # _courseId
    customer_id = models.BigIntegerField(null=True, blank=True)  # _customerId
    eet_subject_id = models.BigIntegerField(null=True, blank=True)  # _eetSubjectId
    employee_id = models.BigIntegerField(null=True, blank=True)  # _employeeId
    related_invoice_id = models.BigIntegerField(null=True, blank=True)  # _relatedInvoiceId
    related_order_id = models.BigIntegerField(null=True, blank=True)  # _relatedOrderId
    source_order_id = models.BigIntegerField(null=True, blank=True)  # _sourceOrderId
    table_id = models.BigIntegerField(null=True, blank=True)  # _tableId
    bkp = models.BigIntegerField(null=True, blank=True)  # bkp
    canceled_date = models.DateTimeField(null=True, blank=True)  # canceledDate
    completed = models.DateTimeField(null=True, blank=True)  # completed
    created = models.DateTimeField(null=True, blank=True)  # created
    currency = models.CharField(max_length=50, null=True, blank=True)  # currency
    document_number = models.CharField(max_length=50, null=True, blank=True)  # documentNumber
    document_type = models.CharField(max_length=50, null=True, blank=True)  # documentType
    external_id = models.CharField(max_length=50, null=True, blank=True)  # externalId
    fik = models.CharField(max_length=50, null=True, blank=True)  # fik
    flags = models.CharField(max_length=50, null=True, blank=True)  # flags
    id = models.BigIntegerField(primary_key=True)  # id
    item_count = models.CharField(max_length=50, null=True, blank=True)  # itemCount
    location_accuracy = models.CharField(max_length=50, null=True, blank=True)  # locationAccuracy
    location_date = models.DateTimeField(null=True, blank=True)  # locationDate
    location_latitude = models.CharField(max_length=50, null=True, blank=True)  # locationLatitude
    location_longitude = models.CharField(max_length=50, null=True, blank=True)  # locationLongitude
    merchant_print_data = models.CharField(max_length=50, null=True, blank=True)  # merchantPrintData
    note = models.CharField(max_length=5000, null=True, blank=True)  # note
    paid = models.BooleanField(default=False)  # paid
    parked = models.BooleanField(default=False)  # parked
    pkp = models.CharField(max_length=50, null=True, blank=True)  # pkp
    points = models.CharField(max_length=50, null=True, blank=True)  # points
    print_data = models.CharField(max_length=50, null=True, blank=True)  # printData
    status = models.CharField(max_length=50, null=True, blank=True)  # status
    tags = models.JSONField(default=list, null=True, blank=True)  # tags (array)
    tip_amount = models.CharField(max_length=50, null=True, blank=True)  # tipAmount
    total_value_rounded = models.CharField(max_length=50, null=True, blank=True)  # totalValueRounded
    updated = models.DateTimeField(null=True, blank=True)  # updated
    version_date = models.DateTimeField(null=True, blank=True)  # versionDate

    def __str__(self):
        return self.name if self.name else str(self.id)




# {
#     "_branchId": "143506730",
#     "_cloudId": "391545764",
#     "_courseId": null,
#     "_customerId": null,
#     "_eetSubjectId": null,
#     "_employeeId": "0",
#     "_relatedInvoiceId": null,
#     "_relatedOrderId": null,
#     "_sellerId": null,
#     "_sourceOrderId": null,
#     "_tableId": null,
#     "bkp": null,
#     "canceledDate": null,
#     "completed": "2022-06-10T12:23:59.377Z",
#     "created": "2022-06-10T12:14:09.67Z",
#     "currency": "PLN",
#     "documentNumber": "20220000001",
#     "documentType": "RECEIPT",
#     "externalId": null,
#     "fik": null,
#     "flags": "20971784",
#     "id": "2224747469551583",
#     "itemCount": "1",
#     "locationAccuracy": null,
#     "locationDate": null,
#     "locationLatitude": null,
#     "locationLongitude": null,
#     "merchantPrintData": null,
#     "note": null,
#     "paid": true,
#     "parked": false,
#     "pkp": null,
#     "points": "0",
#     "printData": null,
#     "status": "closed",
#     "tags": [],
#     "tipAmount": null,
#     "totalValueRounded": "1.7",
#     "updated": "2022-06-10T12:23:59.377Z",
#     "versionDate": "2022-06-10T12:24:00.874Z"
# },
# {
#     "_branchId": "143506730",
#     "_cloudId": "391545764",
#     "_courseId": null,
#     "_customerId": null,
#     "_eetSubjectId": null,
#     "_employeeId": "0",
#     "_relatedInvoiceId": null,
#     "_relatedOrderId": null,
#     "_sellerId": null,
#     "_sourceOrderId": null,
#     "_tableId": null,
#     "bkp": null,
#     "canceledDate": "2022-06-10T12:29:24.027Z",
#     "completed": null,
#     "created": "2022-06-10T12:04:39.891Z",
#     "currency": "PLN",
#     "documentNumber": "0",
#     "documentType": "RECEIPT",
#     "externalId": null,
#     "fik": null,
#     "flags": "0",
#     "id": "3220282234057736",
#     "itemCount": "2",
#     "locationAccuracy": null,
#     "locationDate": null,
#     "locationLatitude": null,
#     "locationLongitude": null,
#     "merchantPrintData": null,
#     "note": "pok101",
#     "paid": false,
#     "parked": true,
#     "pkp": null,
#     "points": "0",
#     "printData": null,
#     "status": "canceled",
#     "tags": [],
#     "tipAmount": null,
#     "totalValueRounded": "26.88",
#     "updated": "2022-06-10T12:29:24.027Z",
#     "versionDate": "2022-06-10T12:29:28.243Z"
# }