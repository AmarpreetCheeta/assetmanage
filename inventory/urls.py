from django.urls import path

from . import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("assets/", views.AssetListView.as_view(), name="asset_list"),
    path("assets/new/", views.AssetCreateView.as_view(), name="asset_create"),
    path("assets/<int:pk>/", views.AssetDetailView.as_view(), name="asset_detail"),
    path("assets/<int:pk>/edit/", views.AssetUpdateView.as_view(), name="asset_update"),
    path("references/<slug:kind>/", views.ReferenceListView.as_view(), name="references"),
    path("references/<slug:kind>/new/", views.ReferenceCreateView.as_view(), name="reference_create"),
    path("references/<slug:kind>/<int:pk>/edit/", views.ReferenceUpdateView.as_view(), name="reference_update"),
    path("assignments/", views.AssignmentListCreateView.as_view(), name="assignments"),
    path("maintenance/", views.MaintenanceListCreateView.as_view(), name="maintenance"),
    path("audits/", views.AuditListCreateView.as_view(), name="audits"),
    path("reports/", views.ReportListView.as_view(), name="reports"),
    path("reports/new/", views.ReportCreateView.as_view(), name="report_create"),
    path("reports/<int:pk>/edit/", views.ReportUpdateView.as_view(), name="report_update"),
    path("reports/<int:pk>/download/", views.download_report, name="report_download"),
    path("users/", views.UserListView.as_view(), name="users"),
    path("users/new/", views.UserCreateView.as_view(), name="user_create"),
    path("users/<int:pk>/edit/", views.UserUpdateView.as_view(), name="user_update"),
]
