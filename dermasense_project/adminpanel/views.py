"""Admin control panel router delegating to Admin_Application."""

from django.shortcuts import redirect
from accounts.decorators import role_required
from accounts.models import CustomUser


@role_required(CustomUser.Role.ADMIN)
def dashboard_view(request):
    return redirect("admin_app:admin_dashboard")
