from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils.translation import gettext_lazy as _

class UserManager(BaseUserManager):
    """ User manager """
    def _create_user(self, username, email, password=None, **extra_fields):
        """Creates and returns a new user using an email address"""
        if not username:
            raise AttributeError("User must set a username")
        if not email:
            raise AttributeError("User must set an email address")
        username = username.lower()
        email = self.normalize_email(email)  # Normalize email
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)  # Hash password
        user.save(using=self._db)  # Save user to database
        return user

    def create_user(self, username, email, password=None, **extra_fields):
        """Creates and returns a normal user"""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_manager", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(username, email, password, **extra_fields)

    def create_superuser(self, username, email, password=None, **extra_fields):
        """Creates and returns a superuser"""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_manager", True)
        extra_fields.setdefault("is_superuser", True)
        return self._create_user(username, email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """ Custom user model """
    username = models.CharField(
        _("Username"), max_length=150, unique=True, help_text="Username for login"
    )
    email = models.EmailField(
        _("Email Address"), max_length=255, unique=True, help_text="Ex: example@example.com"
    )
    name = models.CharField(_("Full Name"), max_length=30, blank=True)
    is_staff = models.BooleanField(_("Staff status"), default=False)
    is_manager = models.BooleanField(_("Manager status"), default=False)
    is_active = models.BooleanField(_("Active"), default=True)
    date_joined = models.DateTimeField(_("Date Joined"), auto_now_add=True)
    last_updated = models.DateTimeField(_("Last Updated"), auto_now=True)
    
    location = models.ForeignKey("nem.Location", on_delete=models.CASCADE, null=True, blank=True)
    dotykacka_employee = models.ForeignKey("api.DotykackaEmployee", on_delete=models.CASCADE, null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'name']

    def __str__(self):
        return self.name
