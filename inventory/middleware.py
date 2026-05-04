from django.shortcuts import redirect
from django.urls import reverse


class CompanyRequiredMiddleware:
    """Ensure non-superusers have a company profile before using the app."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and not request.user.is_superuser:
            allowed = {reverse("logout"), reverse("login")}
            if request.path not in allowed and not hasattr(request.user, "profile"):
                return redirect("logout")
        return self.get_response(request)
