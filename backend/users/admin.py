
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, PointOfSale, DailyPOSAssignment


@admin.register(PointOfSale)
class PointOfSaleAdmin(admin.ModelAdmin):
    """
    Admin interface for PointOfSale model.
    """
    list_display = ('name', 'address', 'city', 'active')
    list_filter = ('city', 'active')

class CustomUserAdmin(UserAdmin):
    """
    Custom admin for CustomUser with role-based access control.
    Admins can manage all users, supervisors can manage their agents.
    """
    list_display = ('username', 'email', 'role', 'phone_number', 'point_of_sale', 'supervisor', 'is_active')
    list_filter = ('role', 'point_of_sale', 'is_active')
    search_fields = ('username', 'email', 'phone_number')
    ordering = ('username',)

    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {'fields': ('role', 'phone_number', 'point_of_sale', 'supervisor')}),
    )

    def get_queryset(self, request):
        """
        Filter queryset based on user's role.
        Admins see all, supervisors see their agents.
        """
        qs = super().get_queryset(request)
        if request.user.role == 'ADMIN':
            return qs
        elif request.user.role == 'SUPERVISOR':
            return qs.filter(role='AGENT', supervisor=request.user)
        return qs.none()

    def has_add_permission(self, request):
        """
        Allow adding users based on role.
        Only admins can add users.
        """
        if request.user.role == 'ADMIN':
            return True
        return False

    def has_change_permission(self, request, obj=None):
        """
        Allow changing users based on role.
        Only admins can change users.
        """
        if request.user.role == 'ADMIN':
            return True
        return False

    def has_delete_permission(self, request, obj=None):
        """
        Allow deleting users based on role.
        Only admins can delete users.
        """
        if request.user.role == 'ADMIN':
            return True
        return False

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """
        Limit supervisor choices in forms.
        Admins can choose any supervisor.
        """
        if db_field.name == 'supervisor':
            if request.user.role == 'ADMIN':
                kwargs['queryset'] = CustomUser.objects.filter(role='SUPERVISOR')
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


@admin.register(DailyPOSAssignment)
class DailyPOSAssignmentAdmin(admin.ModelAdmin):
    """
    Admin interface for DailyPOSAssignment model.
    """
    list_display = ('agent', 'pos', 'date', 'assigned_by', 'is_active', 'created_at')
    list_filter = ('date', 'pos', 'assigned_by', 'is_active')
    search_fields = ('agent__username', 'agent__email', 'pos__name')
    ordering = ('-date', 'agent__username')
    date_hierarchy = 'date'
    
    def get_queryset(self, request):
        """
        Filter queryset based on user's role.
        Admins see all assignments, supervisors see assignments for their agents.
        """
        qs = super().get_queryset(request).select_related('agent', 'pos', 'assigned_by')
        if request.user.role == 'ADMIN':
            return qs
        elif request.user.role == 'SUPERVISOR':
            return qs.filter(agent__supervisor=request.user)
        return qs.none()


admin.site.register(CustomUser, CustomUserAdmin)
