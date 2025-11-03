from rest_framework import permissions

class IsAdmin(permissions.BasePermission):
    """
    Custom permission to only allow admin users to access certain views.
    Admins have full access to manage supervisors and agents.
    """

    def has_permission(self, request, view):
        return request.user and request.user.role == 'ADMIN'

class IsSupervisor(permissions.BasePermission):
    """
    Custom permission to only allow supervisor users to access certain views.
    Supervisors can manage their agents but not other supervisors or admins.
    """

    def has_permission(self, request, view):
        return request.user and request.user.role == 'SUPERVISOR'

class IsAgent(permissions.BasePermission):
    """
    Custom permission to only allow agent users to access certain views.
    Agents have limited access, typically read-only for their own data.
    """

    def has_permission(self, request, view):
        return request.user and request.user.role == 'AGENT'

class IsAdminOrSupervisor(permissions.BasePermission):
    """
    Custom permission to allow admin or supervisor users.
    """

    def has_permission(self, request, view):
        return request.user and request.user.role in ['ADMIN', 'SUPERVISOR']

class IsAdminOrAgent(permissions.BasePermission):
    """
    Custom permission to allow admin or agent users.
    """

    def has_permission(self, request, view):
        return request.user and request.user.role in ['ADMIN', 'AGENT']
