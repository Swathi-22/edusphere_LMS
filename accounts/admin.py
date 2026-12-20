from django.contrib import admin
from django.contrib import messages
from django.contrib.auth.admin import UserAdmin
from .email_service import RegistrationEmailError, send_registration_email
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username','email','role','is_approved','is_active','is_staff',)
    list_filter = ('role','is_approved','is_active',)
    search_fields = ('username','email','first_name','last_name',)
    fieldsets = UserAdmin.fieldsets + (
        ('LMS Information', {
            'fields': (
                'role',
                'is_approved',
                'phone',
                'profile_picture',
            )
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('LMS Information', {
            'fields': (
                'email',
                'role',
                'is_approved',
            )
        }),
    )

    def save_model(self, request, obj, form, change):
        is_new_user = not change
        super().save_model(request, obj, form, change)
        if is_new_user:
            try:
                send_registration_email(obj)
            except RegistrationEmailError as exc:
                self.message_user(request, str(exc), level=messages.WARNING)