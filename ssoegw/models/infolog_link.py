from django.db import models

class InfologLink(models.Model):
    link_id = models.CharField(max_length=50,unique=True, null=True, blank=True)
    href = models.URLField()
    content_type = models.CharField(max_length=255)
    title = models.CharField(max_length=255)
    egroupware_org_app = models.CharField(max_length=255, null=True, blank=True)
    egroupware_org_id = models.CharField(max_length=255, null=True, blank=True)
    infolog = models.ForeignKey('ssoegw.Infolog', to_field='infolog_id', related_name='links', on_delete=models.CASCADE)
    size = models.IntegerField(null=True, blank=True)

    def __str__(self):
        return f"Link: {self.title}"
