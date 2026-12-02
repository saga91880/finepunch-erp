def company(request):
    from .models import CompanyProfile
    if not request.user.is_authenticated:
        return {}
    return {"company": CompanyProfile.get()}
