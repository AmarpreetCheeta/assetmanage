from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import (
    AssetForm,
    AssignmentForm,
    AuditLogForm,
    CategoryForm,
    CompanyUserForm,
    CustomFieldForm,
    DepartmentForm,
    LocationForm,
    MaintenanceTicketForm,
    ReportForm,
    VendorForm,
)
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
from .reporting import report_response


def company_for(user):
    return None if user.is_superuser else user.profile.company


class CompanyScopedMixin(LoginRequiredMixin):
    model = None

    def get_company(self):
        return company_for(self.request.user)

    def get_queryset(self):
        qs = super().get_queryset()
        company = self.get_company()
        return qs if company is None else qs.filter(company=company)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["company"] = self.get_company()
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Saved successfully.")
        return response


class ManagerRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_superuser or (hasattr(user, "profile") and user.profile.can_manage)


class CompanyAdminRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        user = self.request.user
        return user.is_superuser or (hasattr(user, "profile") and user.profile.role == UserProfile.ROLE_ADMIN)


@login_required
def dashboard(request):
    company = company_for(request.user)
    assets = Asset.objects.all() if company is None else Asset.objects.filter(company=company)
    tickets = MaintenanceTicket.objects.all() if company is None else MaintenanceTicket.objects.filter(company=company)
    by_status = assets.values("status").annotate(total=Count("id")).order_by("status")
    by_category = assets.values("category__name").annotate(total=Count("id")).order_by("category__name")
    context = {
        "asset_count": assets.count(),
        "assigned_count": assets.filter(status=Asset.STATUS_ASSIGNED).count(),
        "maintenance_count": assets.filter(status=Asset.STATUS_MAINTENANCE).count(),
        "total_value": assets.aggregate(total=Sum("purchase_cost"))["total"] or 0,
        "open_tickets": tickets.exclude(status=MaintenanceTicket.STATUS_CLOSED).count(),
        "recent_assets": assets.select_related("category", "location")[:8],
        "by_status": by_status,
        "by_category": by_category,
    }
    return render(request, "inventory/dashboard.html", context)


class AssetListView(CompanyScopedMixin, ListView):
    model = Asset
    template_name = "inventory/asset_list.html"
    context_object_name = "assets"
    paginate_by = 20

    def get_queryset(self):
        qs = super().get_queryset().select_related("category", "location", "department", "vendor")
        query = self.request.GET.get("q", "").strip()
        status = self.request.GET.get("status", "")
        if query:
            qs = qs.filter(name__icontains=query) | qs.filter(asset_tag__icontains=query) | qs.filter(serial_number__icontains=query)
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["statuses"] = Asset.STATUS_CHOICES
        context["custom_fields"] = CustomField.objects.filter(company=self.get_company(), show_in_list=True) if self.get_company() else []
        return context


class AssetDetailView(CompanyScopedMixin, DetailView):
    model = Asset
    template_name = "inventory/asset_detail.html"
    context_object_name = "asset"

    def get_queryset(self):
        return super().get_queryset().select_related("category", "location", "department", "vendor")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["custom_fields"] = CustomField.objects.filter(company=self.object.company)
        context["assignments"] = self.object.assignments.all()
        context["tickets"] = self.object.maintenance_tickets.all()
        context["audits"] = self.object.audit_logs.all()[:10]
        return context


class AssetCreateView(ManagerRequiredMixin, CompanyScopedMixin, CreateView):
    model = Asset
    form_class = AssetForm
    template_name = "inventory/form.html"


class AssetUpdateView(ManagerRequiredMixin, CompanyScopedMixin, UpdateView):
    model = Asset
    form_class = AssetForm
    template_name = "inventory/form.html"


class ReferenceListView(CompanyScopedMixin, ListView):
    template_name = "inventory/reference_list.html"
    context_object_name = "items"

    reference = {
        "categories": (Category, CategoryForm, "Categories"),
        "locations": (Location, LocationForm, "Locations"),
        "departments": (Department, DepartmentForm, "Departments"),
        "vendors": (Vendor, VendorForm, "Vendors"),
        "custom-fields": (CustomField, CustomFieldForm, "Custom Fields"),
    }

    def dispatch(self, request, *args, **kwargs):
        self.model, self.form_class, self.title = self.reference[kwargs["kind"]]
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.title
        context["kind"] = self.kwargs["kind"]
        context["form"] = self.form_class(company=self.get_company())
        return context


class ReferenceCreateView(ManagerRequiredMixin, CompanyScopedMixin, CreateView):
    template_name = "inventory/form.html"
    success_url = reverse_lazy("references", kwargs={"kind": "categories"})
    reference = ReferenceListView.reference

    def dispatch(self, request, *args, **kwargs):
        self.model, self.form_class, self.title = self.reference[kwargs["kind"]]
        self.success_url = reverse_lazy("references", kwargs={"kind": kwargs["kind"]})
        return super().dispatch(request, *args, **kwargs)


class ReferenceUpdateView(ManagerRequiredMixin, CompanyScopedMixin, UpdateView):
    template_name = "inventory/form.html"
    reference = ReferenceListView.reference

    def dispatch(self, request, *args, **kwargs):
        self.model, self.form_class, self.title = self.reference[kwargs["kind"]]
        self.success_url = reverse_lazy("references", kwargs={"kind": kwargs["kind"]})
        return super().dispatch(request, *args, **kwargs)


class AssignmentListCreateView(ManagerRequiredMixin, CompanyScopedMixin, CreateView):
    model = Assignment
    form_class = AssignmentForm
    template_name = "inventory/list_form.html"
    success_url = reverse_lazy("assignments")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Assignments"
        context["items"] = self.get_queryset().select_related("asset")
        return context

    def form_valid(self, form):
        response = super().form_valid(form)
        asset = form.instance.asset
        asset.assigned_to = form.instance.assigned_to if not form.instance.returned_on else ""
        asset.status = Asset.STATUS_ASSIGNED if not form.instance.returned_on else Asset.STATUS_AVAILABLE
        asset.save(update_fields=["assigned_to", "status", "updated_at"])
        return response


class MaintenanceListCreateView(ManagerRequiredMixin, CompanyScopedMixin, CreateView):
    model = MaintenanceTicket
    form_class = MaintenanceTicketForm
    template_name = "inventory/list_form.html"
    success_url = reverse_lazy("maintenance")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Maintenance"
        context["items"] = self.get_queryset().select_related("asset")
        return context


class AuditListCreateView(ManagerRequiredMixin, CompanyScopedMixin, CreateView):
    model = AuditLog
    form_class = AuditLogForm
    template_name = "inventory/list_form.html"
    success_url = reverse_lazy("audits")

    def form_valid(self, form):
        form.instance.performed_by = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Audits"
        context["items"] = self.get_queryset().select_related("asset", "performed_by")
        return context


class ReportListView(CompanyScopedMixin, ListView):
    model = SavedReport
    template_name = "inventory/report_list.html"
    context_object_name = "reports"


class ReportCreateView(ManagerRequiredMixin, CompanyScopedMixin, CreateView):
    model = SavedReport
    form_class = ReportForm
    template_name = "inventory/form.html"
    success_url = reverse_lazy("reports")


class ReportUpdateView(ManagerRequiredMixin, CompanyScopedMixin, UpdateView):
    model = SavedReport
    form_class = ReportForm
    template_name = "inventory/form.html"
    success_url = reverse_lazy("reports")


@login_required
def download_report(request, pk):
    company = company_for(request.user)
    qs = SavedReport.objects.all() if company is None else SavedReport.objects.filter(company=company)
    report = get_object_or_404(qs, pk=pk)
    return report_response(report)


class UserListView(CompanyAdminRequiredMixin, LoginRequiredMixin, ListView):
    model = User
    template_name = "inventory/user_list.html"
    context_object_name = "users"

    def get_queryset(self):
        company = company_for(self.request.user)
        if company is None:
            return User.objects.select_related("profile", "profile__company")
        return User.objects.select_related("profile").filter(profile__company=company)


class UserCreateView(CompanyAdminRequiredMixin, LoginRequiredMixin, CreateView):
    model = User
    form_class = CompanyUserForm
    template_name = "inventory/form.html"
    success_url = reverse_lazy("users")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["company"] = company_for(self.request.user)
        return kwargs


class UserUpdateView(CompanyAdminRequiredMixin, LoginRequiredMixin, UpdateView):
    model = User
    form_class = CompanyUserForm
    template_name = "inventory/form.html"
    success_url = reverse_lazy("users")

    def get_queryset(self):
        company = company_for(self.request.user)
        return User.objects.all() if company is None else User.objects.filter(profile__company=company)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["company"] = company_for(self.request.user)
        return kwargs
