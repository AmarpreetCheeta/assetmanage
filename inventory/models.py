from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Company(TimeStampedModel):
    name = models.CharField(max_length=160, unique=True)
    code = models.SlugField(max_length=32, unique=True)
    industry = models.CharField(max_length=120, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserProfile(TimeStampedModel):
    ROLE_ADMIN = "admin"
    ROLE_MANAGER = "manager"
    ROLE_VIEWER = "viewer"
    ROLE_CHOICES = [
        (ROLE_ADMIN, "Company Admin"),
        (ROLE_MANAGER, "Asset Manager"),
        (ROLE_VIEWER, "Viewer"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="users")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_MANAGER)

    def __str__(self):
        return f"{self.user.get_username()} - {self.company}"

    @property
    def can_manage(self):
        return self.role in {self.ROLE_ADMIN, self.ROLE_MANAGER}


class CompanyScopedModel(TimeStampedModel):
    company = models.ForeignKey(Company, on_delete=models.CASCADE)

    class Meta:
        abstract = True


class Category(CompanyScopedModel):
    name = models.CharField(max_length=120)
    depreciation_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Location(CompanyScopedModel):
    name = models.CharField(max_length=120)
    address = models.TextField(blank=True)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Department(CompanyScopedModel):
    name = models.CharField(max_length=120)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return self.name


class Vendor(CompanyScopedModel):
    name = models.CharField(max_length=160)
    contact_name = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return self.name


class CustomField(CompanyScopedModel):
    TYPE_TEXT = "text"
    TYPE_NUMBER = "number"
    TYPE_DATE = "date"
    TYPE_BOOLEAN = "boolean"
    TYPE_CHOICE = "choice"
    TYPE_CHOICES = [
        (TYPE_TEXT, "Text"),
        (TYPE_NUMBER, "Number"),
        (TYPE_DATE, "Date"),
        (TYPE_BOOLEAN, "Yes/No"),
        (TYPE_CHOICE, "Choice"),
    ]

    name = models.CharField(max_length=120)
    field_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default=TYPE_TEXT)
    choices = models.TextField(blank=True, help_text="One option per line for choice fields.")
    required = models.BooleanField(default=False)
    show_in_list = models.BooleanField(default=False)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def option_list(self):
        return [line.strip() for line in self.choices.splitlines() if line.strip()]


class Asset(CompanyScopedModel):
    STATUS_AVAILABLE = "available"
    STATUS_ASSIGNED = "assigned"
    STATUS_MAINTENANCE = "maintenance"
    STATUS_RETIRED = "retired"
    STATUS_LOST = "lost"
    STATUS_CHOICES = [
        (STATUS_AVAILABLE, "Available"),
        (STATUS_ASSIGNED, "Assigned"),
        (STATUS_MAINTENANCE, "In Maintenance"),
        (STATUS_RETIRED, "Retired"),
        (STATUS_LOST, "Lost"),
    ]

    asset_tag = models.CharField(max_length=80)
    name = models.CharField(max_length=160)
    serial_number = models.CharField(max_length=120, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="assets")
    location = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="assets", null=True, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="assets", null=True, blank=True)
    vendor = models.ForeignKey(Vendor, on_delete=models.PROTECT, related_name="assets", null=True, blank=True)
    assigned_to = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_AVAILABLE)
    purchase_date = models.DateField(null=True, blank=True)
    purchase_cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    warranty_expiry = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    custom_values = models.JSONField(default=dict, blank=True)

    class Meta:
        unique_together = ("company", "asset_tag")
        ordering = ["asset_tag"]

    def __str__(self):
        return f"{self.asset_tag} - {self.name}"

    def get_absolute_url(self):
        return reverse("asset_detail", args=[self.pk])

    def clean(self):
        related = [self.category, self.location, self.department, self.vendor]
        for item in [obj for obj in related if obj]:
            if item.company_id != self.company_id:
                raise ValidationError("Related records must belong to the same company.")

    @property
    def book_value(self):
        if not self.purchase_cost or not self.purchase_date or not self.category.depreciation_rate:
            return self.purchase_cost
        years = max((timezone.localdate() - self.purchase_date).days / 365, 0)
        value = float(self.purchase_cost) * ((1 - float(self.category.depreciation_rate) / 100) ** years)
        return round(max(value, 0), 2)


class Assignment(CompanyScopedModel):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="assignments")
    assigned_to = models.CharField(max_length=160)
    assigned_on = models.DateField(default=timezone.localdate)
    returned_on = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-assigned_on"]

    def __str__(self):
        return f"{self.asset} to {self.assigned_to}"

    @property
    def summary(self):
        return self.assigned_to

    @property
    def state(self):
        return "Returned" if self.returned_on else "Assigned"


class MaintenanceTicket(CompanyScopedModel):
    STATUS_OPEN = "open"
    STATUS_PROGRESS = "progress"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_PROGRESS, "In Progress"),
        (STATUS_CLOSED, "Closed"),
    ]

    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="maintenance_tickets")
    title = models.CharField(max_length=160)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    scheduled_date = models.DateField(null=True, blank=True)
    completed_date = models.DateField(null=True, blank=True)
    cost = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-scheduled_date", "-created_at"]

    def __str__(self):
        return self.title

    @property
    def summary(self):
        return self.title

    @property
    def state(self):
        return self.get_status_display()


class AuditLog(CompanyScopedModel):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="audit_logs")
    action = models.CharField(max_length=120)
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.asset}"

    @property
    def summary(self):
        return self.action

    @property
    def state(self):
        return self.created_at


class SavedReport(CompanyScopedModel):
    FORMAT_CSV = "csv"
    FORMAT_XLSX = "xlsx"
    FORMAT_CHOICES = [(FORMAT_CSV, "CSV"), (FORMAT_XLSX, "Excel")]

    name = models.CharField(max_length=160)
    columns = models.JSONField(default=list)
    filters = models.JSONField(default=dict, blank=True)
    file_format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default=FORMAT_XLSX)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["name"]

    def __str__(self):
        return self.name
