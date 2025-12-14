from django.db import models

class DotykackaBranch(models.Model):
    branch_id = models.BigIntegerField(primary_key=True)  # id (primary key chuẩn)
    cloud_id = models.BigIntegerField(db_index=True)  # _cloudId
    name = models.CharField(max_length=255, null=True, blank=True)  # name
    flags = models.CharField(max_length=255, null=True, blank=True)  # flags
    features = models.CharField(max_length=255, null=True, blank=True)  # features
    version_date = models.DateTimeField(null=True, blank=True)  # versionDate
    deleted = models.BooleanField(default=False)  # deleted
    display = models.BooleanField(default=True)  # display
    created = models.DateTimeField(null=True, blank=True)  # created
    
    def __str__(self):
        return self.name if self.name else str(self.branch_id)
    

# {
#     "_cloudId": "391545764",
#     "created": "2022-07-19T11:08:25.389Z",
#     "deleted": False,
#     "display": True,
#     "features": "2251799813685247",
#     "flags": "0",
#     "id": "103435248",
#     "name": "lody",
#     "versionDate": "2022-10-12T00:04:05.488Z"
# },