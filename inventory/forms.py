from django import forms
from django.contrib.auth.models import User
from django.db import transaction

from .models import (
    Asset,
    Assignment,
    AuditLog,
    Category,
    CustomField,
    Department,
    Location,
    MaintenanceTicket,
    SavedReport,
    UserProfile,
    Vendor,
)


class CompanyFormMixin:
    company_scoped_fields = ()

    def __init__(self, *args, company=None, **kwargs):
        self.company = company
        super().__init__(*args, **kwargs)
        for field_name in self.company_scoped_fields:
            if field_name in self.fields:
                self.fields[field_name].queryset = self.fields[field_name].queryset.filter(company=company)

    def save(self, commit=True):
        obj = super().save(commit=False)
        if self.company and not obj.company_id:
            obj.company = self.company
        if commit:
            obj.save()
            self.save_m2m()
        return obj


class CategoryForm(CompanyFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "depreciation_rate"]


class LocationForm(CompanyFormMixin, forms.ModelForm):
    class Meta:
        model = Location
        fields = ["name", "address"]


class DepartmentForm(CompanyFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = ["name"]


class VendorForm(CompanyFormMixin, forms.ModelForm):
    class Meta:
        model = Vendor
        fields = ["name", "contact_name", "email", "phone"]


class CustomFieldForm(CompanyFormMixin, forms.ModelForm):
    class Meta:
        model = CustomField
        fields = ["name", "field_type", "choices", "required", "show_in_list"]


class AssetForm(CompanyFormMixin, forms.ModelForm):
    company_scoped_fields = ("category", "location", "department", "vendor")

    class Meta:
        model = Asset
        fields = [
            "asset_tag",
            "name",
            "serial_number",
            "category",
            "location",
            "department",
            "vendor",
            "assigned_to",
            "status",
            "purchase_date",
            "purchase_cost",
            "warranty_expiry",
            "notes",
        ]
        widgets = {
            "purchase_date": forms.DateInput(attrs={"type": "date"}),
            "warranty_expiry": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, company=company, **kwargs)
        self.custom_fields = list(CustomField.objects.filter(company=company))
        custom_values = self.instance.custom_values or {}
        for custom in self.custom_fields:
            field_name = f"custom_{custom.pk}"
            initial = custom_values.get(str(custom.pk), "")
            if custom.field_type == CustomField.TYPE_NUMBER:
                field = forms.DecimalField(required=custom.required, initial=initial)
            elif custom.field_type == CustomField.TYPE_DATE:
                field = forms.DateField(required=custom.required, initial=initial, widget=forms.DateInput(attrs={"type": "date"}))
            elif custom.field_type == CustomField.TYPE_BOOLEAN:
                field = forms.BooleanField(required=False, initial=bool(initial))
            elif custom.field_type == CustomField.TYPE_CHOICE:
                choices = [("", "---------")] + [(option, option) for option in custom.option_list]
                field = forms.ChoiceField(required=custom.required, initial=initial, choices=choices)
            else:
                field = forms.CharField(required=custom.required, initial=initial)
            field.label = custom.name
            self.fields[field_name] = field

    def save(self, commit=True):
        obj = super().save(commit=False)
        values = {}
        for custom in self.custom_fields:
            value = self.cleaned_data.get(f"custom_{custom.pk}")
            if value not in ("", None):
                values[str(custom.pk)] = str(value) if custom.field_type != CustomField.TYPE_BOOLEAN else bool(value)
        obj.custom_values = values
        if commit:
            obj.save()
        return obj


class AssignmentForm(CompanyFormMixin, forms.ModelForm):
    company_scoped_fields = ("asset",)

    class Meta:
        model = Assignment
        fields = ["asset", "assigned_to", "assigned_on", "returned_on", "notes"]
        widgets = {
            "assigned_on": forms.DateInput(attrs={"type": "date"}),
            "returned_on": forms.DateInput(attrs={"type": "date"}),
        }


class MaintenanceTicketForm(CompanyFormMixin, forms.ModelForm):
    company_scoped_fields = ("asset",)

    class Meta:
        model = MaintenanceTicket
        fields = ["asset", "title", "status", "scheduled_date", "completed_date", "cost", "notes"]
        widgets = {
            "scheduled_date": forms.DateInput(attrs={"type": "date"}),
            "completed_date": forms.DateInput(attrs={"type": "date"}),
        }


class AuditLogForm(CompanyFormMixin, forms.ModelForm):
    company_scoped_fields = ("asset",)

    class Meta:
        model = AuditLog
        fields = ["asset", "action", "notes"]


class ReportForm(CompanyFormMixin, forms.ModelForm):
    BASE_COLUMNS = [
        ("asset_tag", "Asset Tag"),
        ("name", "Name"),
        ("serial_number", "Serial Number"),
        ("category", "Category"),
        ("status", "Status"),
        ("location", "Location"),
        ("department", "Department"),
        ("vendor", "Vendor"),
        ("assigned_to", "Assigned To"),
        ("purchase_date", "Purchase Date"),
        ("purchase_cost", "Purchase Cost"),
        ("warranty_expiry", "Warranty Expiry"),
        ("book_value", "Book Value"),
    ]

    columns = forms.MultipleChoiceField(widget=forms.CheckboxSelectMultiple, choices=BASE_COLUMNS, required=True)
    status = forms.ChoiceField(required=False, choices=[("", "Any status")] + Asset.STATUS_CHOICES)
    category = forms.ModelChoiceField(required=False, queryset=Category.objects.none())

    class Meta:
        model = SavedReport
        fields = ["name", "columns", "status", "category", "file_format"]

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, company=company, **kwargs)
        custom_choices = [(f"custom:{field.pk}", f"Custom: {field.name}") for field in CustomField.objects.filter(company=company)]
        self.fields["columns"].choices = self.BASE_COLUMNS + custom_choices
        self.fields["category"].queryset = Category.objects.filter(company=company)
        if self.instance.pk:
            self.fields["columns"].initial = self.instance.columns
            self.fields["status"].initial = self.instance.filters.get("status", "")
            category_id = self.instance.filters.get("category")
            if category_id:
                self.fields["category"].initial = category_id

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.columns = self.cleaned_data["columns"]
        category = self.cleaned_data.get("category")
        obj.filters = {
            "status": self.cleaned_data.get("status") or "",
            "category": category.pk if category else "",
        }
        if self.company and not obj.company_id:
            obj.company = self.company
        if commit:
            obj.save()
        return obj


class CompanyUserForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput, required=False)
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active", "password", "role"]

    def __init__(self, *args, company=None, **kwargs):
        self.company = company
        super().__init__(*args, **kwargs)
        if self.instance.pk and hasattr(self.instance, "profile"):
            self.fields["role"].initial = self.instance.profile.role
        if not self.instance.pk:
            self.fields["password"].required = True

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password")
        if password:
            user.set_password(password)
        if commit:
            user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults={"company": self.company, "role": self.cleaned_data["role"]},
            )
        return user
