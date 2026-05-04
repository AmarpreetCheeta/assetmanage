def current_company(request):
    if request.user.is_authenticated and hasattr(request.user, "profile"):
        return {"current_company": request.user.profile.company}
    return {"current_company": None}
