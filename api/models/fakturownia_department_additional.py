from django.db import models

class FakturowniaDepartmentAdditional(models.Model):
    fakturownia_department = models.ForeignKey("api.FakturowniaDepartment", on_delete=models.CASCADE)
    bdo_no = models.CharField(max_length=255, null=True, blank=True)
    default_exempt_tax_kind = models.CharField(max_length=255, null=True, blank=True)
    wd_pattern_pzk = models.CharField(max_length=255, null=True, blank=True)
    wd_pattern_wzk = models.CharField(max_length=255, null=True, blank=True)
    wd_pattern_rw = models.CharField(max_length=255, null=True, blank=True)
    wd_pattern_pw = models.CharField(max_length=255, null=True, blank=True)
    warehouse_document_email_subject = models.CharField(max_length=255, null=True, blank=True)
    warehouse_document_email_template_kind = models.CharField(max_length=255, null=True, blank=True)
    warehouse_document_email_template = models.CharField(max_length=255, null=True, blank=True)
    overdue_print_text_kind = models.CharField(max_length=255, null=True, blank=True)
    formal_letter_print_text_kind = models.CharField(max_length=255, null=True, blank=True)
    
    def __str__(self):
        return self.fakturownia_department.name