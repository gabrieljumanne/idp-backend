from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from .models import IdentityUser, AuditEvent


@admin.register(IdentityUser)
class IdentityUserAdmin(UserAdmin):

    list_display = (
        'email', 'full_name', 'trust_level', 'status',
        'email_verified', 'phone_verified', 'created_at',
    )
    list_filter = ('trust_level', 'status', 'email_verified', 'is_staff')
    search_fields = ('email', 'full_name', 'phone_number', 'global_id')
    ordering = ('-created_at',)
    readonly_fields = (
        'id', 'global_id', 'created_at', 'updated_at',
        'last_login_at', 'email_verified_at', 'phone_verified_at',
    )

    fieldsets = (
        (_('Login'), {'fields': ('email', 'password')}),
        (_('Identity'), {'fields': (
            'full_name', 'date_of_birth', 'nationality',
            'national_id', 'gender', 'preferred_language',
        )}),
        (_('Contact'), {'fields': (
            'phone_number', 'email_verified', 'phone_verified',
            'email_verified_at', 'phone_verified_at',
        )}),
        (_('Trust & status'), {'fields': ('trust_level', 'status')}),
        (_('Permissions'), {'fields': (
            'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions',
        )}),
        (_('System'), {'fields': (
            'id', 'global_id', 'created_at', 'updated_at', 'last_login_at',
        )}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'full_name', 'password1', 'password2'),
        }),
    )
    
    
@admin.register(AuditEvent)
class AudityEventAdmin(admin.ModelAdmin):
    """_summary_
        Read-only admin. Nobody should ever edit or delete audit logs
    through the admin interface either.
    """
    
    list_display = (
        'created_at', 'event_type', 'user_email',
        'ip_address', 'service_name',
    )
    list_filter   = ('event_type', 'service_name', 'created_at')
    search_fields = ('user__email', 'ip_address', 'service_name', 'event_type')
    ordering      = ('-created_at',)
    readonly_fields = (
        'id', 'user', 'event_type', 'ip_address',
        'user_agent', 'service_name', 'metadata', 'created_at',
    )
    
    def user_email(self, obj):
        return obj.user.email if obj.user else '—'
    user_email.short_description = 'User'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    fieldsets = (
        (_('Event'), {'fields': ('event_type', 'service_name', 'created_at')}),
        (_('Actor'), {'fields': ('user', 'ip_address', 'user_agent')}),
        (_('Payload'), {'fields': ('metadata',)}),
        (_('System'), {'fields': ('id',)}),
    )
