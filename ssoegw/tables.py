import django_tables2 as tables
from django.utils.html import format_html
from django.urls import reverse
from .models import Employee, Infolog, Address, EmailAlias, UserRole, InfologLink
from django.contrib.auth.models import Group

class GroupTable(tables.Table):
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')

    class Meta:
        model = Group
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'name', 'permissions')
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('ssoegw:edit_group', kwargs={'pk': record.pk})
        )
        
class AddressTable(tables.Table):
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')

    class Meta:
        model = Address
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'user', 'street_address', 'locality', 'region', 'postal_code', 'country')
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('ssoegw:edit_address', kwargs={'pk': record.pk})
        )

class EmailAliasTable(tables.Table):
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')

    class Meta:
        model = EmailAlias
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'user', 'alias')
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('ssoegw:edit_email_alias', kwargs={'pk': record.pk})
        )

class UserRoleTable(tables.Table):
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')

    class Meta:
        model = UserRole
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'name')
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('ssoegw:edit_user_role', kwargs={'pk': record.pk})
        )

class EmployeeTable(tables.Table):
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')

    class Meta:
        model = Employee
        template_name = "django_tables2/bootstrap.html"
        fields = ('id','user', 'email_verified', 'phone_number', 'phone_number_verified', 'addresses', 'family_name', 'given_name', 'middle_name', 'nickname', 'profile', 'picture', 'website', 'gender', 'birthdate', 'zoneinfo', 'locale', 'updated_at', 'roles', 'groups', 'email_aliases')  # Include the fields you want to show in the table
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('ssoegw:edit_employee_register', kwargs={'pk': record.pk})
        )

class InfologTable(tables.Table):
    participants = tables.Column(verbose_name='Participants')
    edit = tables.Column(empty_values=(), orderable=False, verbose_name='Edit')
    class Meta:
        model = Infolog
        template_name = "django_tables2/bootstrap.html"
        fields = ('id', 'infolog_id', 'uid', 'title', 'infolog_type', 'status', 'progress', 'priority', 'start', 'due', 'created', 'infolog_participants')

    def render_participants(self, record):
        return ", ".join([f"{participant.name} ({participant.email})" for participant in record.participants.all()])
    
    def render_edit(self, record):
        # Return a button with data-url attribute
        return format_html(
            '<button class="btn btn-secondary edit-button" data-url="{}">Edit</button>',
            reverse('ssoegw:edit_infolog_register', kwargs={'infolog_id': record.infolog_id})
        )
        
class InfologLinkTable(tables.Table):
    class Meta:
        model = InfologLink
        template_name = "django_tables2/bootstrap.html"
        fields = ('link_id', 'href', 'content_type', 'title', 'egroupware_org_app', 'egroupware_org_id', 'infolog', 'size')