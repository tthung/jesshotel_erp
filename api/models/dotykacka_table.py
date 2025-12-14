from django.db import models

class DotykackaTable(models.Model):
    id = models.BigIntegerField(primary_key=True)  # id
    name = models.CharField(max_length=255, null=True, blank=True) # name
    branch_id = models.BigIntegerField(null=True, blank=True)  # _branchId
    cloud_id = models.BigIntegerField(db_index=True)  # _cloudId
    seller_id = models.BigIntegerField(null=True, blank=True)  # _sellerId
    table_group_id = models.BigIntegerField(null=True, blank=True)  # _tableGroupId
    display = models.BooleanField(default=False)  # display
    enabled = models.BooleanField(default=True)  # enabled
    location_name = models.CharField(max_length=255, null=True, blank=True)  # locationName
    position_x = models.CharField(max_length=50, null=True, blank=True)  # positionX
    position_y = models.CharField(max_length=50, null=True, blank=True)  # positionY
    rotation = models.CharField(max_length=50, null=True, blank=True)  # rotation
    seats = models.CharField(max_length=50, null=True, blank=True)  # seats
    tags = models.JSONField(default=list, null=True, blank=True)  # tags (array)
    type = models.CharField(max_length=50, null=True, blank=True)  # type
    version_date = models.DateTimeField(null=True, blank=True)  # versionDate
    
    def __str__(self):
        return self.name if self.name else str(self.id)


# {
#     "_branchId": "152813558",
#     "_cloudId": "391545764",
#     "_sellerId": null,
#     "_tableGroupId": "1868733336358284",
#     "display": false,
#     "enabled": true,
#     "id": "488768934190873",
#     "locationName": "Ogródek Restauracja NEM ASIAN FUSION",
#     "name": "",
#     "positionX": "1160",
#     "positionY": "280",
#     "rotation": "0",
#     "seats": "4",
#     "tags": [],
#     "type": "SQUARE",
#     "versionDate": "2022-06-22T13:55:00.145Z"
# },