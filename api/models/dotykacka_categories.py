# api/models/dotykacka_categories.py
from django.db import models

class DotykackaCategory(models.Model):
    cloud_id = models.BigIntegerField(db_index=True)  # _cloudId
    category_id = models.BigIntegerField(primary_key=True)  # id (primary key chuẩn)
    default_course_id = models.BigIntegerField(null=True, blank=True)  # _defaultCourseId
    eet_subject_id = models.BigIntegerField(null=True, blank=True)  # _eetSubjectId

    deleted = models.BooleanField(default=False)  # deleted
    display = models.BooleanField(default=True)  # display
    external_id = models.CharField(max_length=255, null=True, blank=True)  # externalId
    flags = models.BigIntegerField(default=0, null=True, blank=True)  # flags
    hex_color = models.CharField(max_length=7, null=True, blank=True)  # hexColor

    margin = models.CharField(max_length=50, null=True, blank=True)  # margin
    max_discount = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # maxDiscount
    modified_by = models.CharField(max_length=50, null=True, blank=True)  # modifiedBy
    name = models.CharField(max_length=255, null=True, blank=True)  # name
    sort_order = models.BigIntegerField(null=True, blank=True)  # sortOrder
    tags = models.JSONField(default=list, null=True, blank=True)  # tags (array)
    translated_name = models.JSONField(default=dict, null=True, blank=True)  # translatedName (map)
    vat = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)  # vat
    version_date = models.DateTimeField(null=True, blank=True)  # versionDate

    def __str__(self):
        return self.name if self.name else str(self.category_id)