from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied


def is_dashboard_admin(user):
    return user.is_authenticated and user.is_active and (user.is_staff or user.is_superuser)


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return is_dashboard_admin(self.request.user)

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied
        return super().handle_no_permission()


class SuperuserRequiredMixin(AdminRequiredMixin):
    """For sensitive actions like promoting/demoting admins."""
    def test_func(self):
        return super().test_func() and self.request.user.is_superuser