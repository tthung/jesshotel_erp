from django.db import models
from accounts.models.user import User
from django.contrib.auth.models import Group
from django.utils.translation import gettext_lazy as _


class Employee(models.Model):
    """ Employee model, mở rộng thông tin từ User """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='employee')
    email_verified = models.BooleanField(_("Email Verified"), default=False)
    phone_number = models.CharField(_("Phone Number"), max_length=20, blank=True, null=True)
    phone_number_verified = models.BooleanField(_("Phone Number Verified"), default=False)
    
    # Thay đổi từ JSONField sang mối quan hệ với Address
    addresses = models.ManyToManyField('ssoegw.Address', related_name="employees", blank=True)

    # Thay đổi từ JSONField sang mối quan hệ với Role và Group
    roles = models.ManyToManyField('ssoegw.UserRole', related_name="employees", blank=True)
    groups = models.ManyToManyField(Group, related_name="employees", blank=True)

    # Thay đổi từ JSONField sang mối quan hệ với EmailAlias
    email_aliases = models.ManyToManyField('ssoegw.EmailAlias', related_name="employees", blank=True)

    family_name = models.CharField(_("Family Name"), max_length=100, blank=True, null=True)
    given_name = models.CharField(_("Given Name"), max_length=100, blank=True, null=True)
    middle_name = models.CharField(_("Middle Name"), max_length=100, blank=True, null=True)
    nickname = models.CharField(_("Nickname"), max_length=100, blank=True, null=True)
    profile = models.URLField(_("Profile URL"), max_length=500, blank=True, null=True)
    picture = models.URLField(_("Picture URL"), max_length=500, blank=True, null=True)
    website = models.URLField(_("Website"), max_length=500, blank=True, null=True)
    gender = models.CharField(
        _("Gender"),
        max_length=6,
        blank=True,
        null=True,
        choices=[
            ("male", "Male"),
            ("female", "Female"),
        ],
        default=None,
    )
    birthdate = models.DateField(_("Birthdate"), blank=True, null=True)
    zoneinfo = models.CharField(_("Zone Info"), max_length=50, blank=True, null=True)
    locale = models.CharField(_("Locale"), max_length=10, blank=True, null=True)
    updated_at = models.DateTimeField(_("Updated At"), blank=True, null=True)

    def __str__(self):
        return f"Employee: {self.user.username}"

    @property
    def full_name(self):
        """Trả về tên đầy đủ của nhân viên"""
        return f"{self.family_name or ''} {self.middle_name or ''} {self.given_name or ''}".strip()