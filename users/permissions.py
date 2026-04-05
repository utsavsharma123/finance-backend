from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """Only admin users can access."""
    message = "Access denied. Admin role required."

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role == 'admin'
        )


class IsAnalystOrAdmin(BasePermission):
    """Analyst or Admin users can access."""
    message = "Access denied. Analyst or Admin role required."

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role in ['analyst', 'admin']
        )


class IsAnyAuthenticatedRole(BasePermission):
    """Any authenticated user (viewer, analyst, admin) can access."""
    message = "Access denied. Authentication required."

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.role in ['viewer', 'analyst', 'admin']
        )


class IsActiveUser(BasePermission):
    """Only active users can access."""
    message = "Your account has been deactivated."

    def has_permission(self, request, view):
        return bool(
            request.user and
            request.user.is_authenticated and
            request.user.is_active
        )
