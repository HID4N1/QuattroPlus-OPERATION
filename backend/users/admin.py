from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, PointOfSale
from .permessions import IsAdmin, IsSupervisor

@admin.register(PointOfSale)
class PointOfSaleAdmin(admin.ModelAdmin):
    """
    Admin interface for PointOfSale model.
    """
    list_display = ('name', 'address', 'city')
    list_filter = ('city',)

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
        ('Additional Info', {'fields': ('role', 'phone_number', 'point_of_sale', 'supervisor', 'supervised_pos')}),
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
        Admins can add anyone, supervisors can add agents.
        """
        if request.user.role == 'ADMIN':
            return True
        elif request.user.role == 'SUPERVISOR':
            return True
        return False

    def has_change_permission(self, request, obj=None):
        """
        Allow changing users based on role and ownership.
        """
        if request.user.role == 'ADMIN':
            return True
        elif request.user.role == 'SUPERVISOR' and obj and obj.role == 'AGENT' and obj.supervisor == request.user:
            return True
        return False

    def has_delete_permission(self, request, obj=None):
        """
        Allow deleting users based on role and ownership.
        """
        if request.user.role == 'ADMIN':
            return True
        elif request.user.role == 'SUPERVISOR' and obj and obj.role == 'AGENT' and obj.supervisor == request.user:
            return True
        return False

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """
        Limit supervisor choices in forms.
        Admins can choose any supervisor, supervisors can only choose themselves.
        """
        if db_field.name == 'supervisor':
            if request.user.role == 'ADMIN':
                kwargs['queryset'] = CustomUser.objects.filter(role='SUPERVISOR')
            elif request.user.role == 'SUPERVISOR':
                kwargs['queryset'] = CustomUser.objects.filter(id=request.user.id)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

admin.site.register(CustomUser, CustomUserAdmin)
