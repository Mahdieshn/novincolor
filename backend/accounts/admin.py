from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Address, User
from .phone import normalize_phone


class UserCreationForm(forms.ModelForm):
    password1 = forms.CharField(label="رمز عبور", widget=forms.PasswordInput, required=False)
    password2 = forms.CharField(label="تکرار رمز عبور", widget=forms.PasswordInput, required=False)

    class Meta:
        model = User
        fields = ("phone", "first_name", "last_name")

    def clean_phone(self):
        return normalize_phone(self.cleaned_data["phone"])

    def clean_password2(self):
        p1, p2 = self.cleaned_data.get("password1"), self.cleaned_data.get("password2")
        if p1 != p2:
            raise forms.ValidationError("رمزها یکسان نیستند.")
        return p2

    def save(self, commit=True):
        user = super().save(commit=False)
        password = self.cleaned_data.get("password1")
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        if commit:
            user.save()
        return user


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = UserCreationForm
    list_display = ("phone", "first_name", "last_name", "phone_verified", "is_staff", "date_joined")
    list_filter = ("is_staff", "is_superuser", "is_active", "phone_verified")
    search_fields = ("phone", "first_name", "last_name", "email")
    ordering = ("-date_joined",)
    readonly_fields = ("last_login", "date_joined", "legacy_id", "legacy_billing")

    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("اطلاعات شخصی", {"fields": ("first_name", "last_name", "email", "phone_verified", "legacy_id", "legacy_billing")}),
        ("دسترسی‌ها", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("تاریخ‌ها", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("phone", "first_name", "last_name", "password1", "password2")}),
    )


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("user", "province", "city", "created_at")
    search_fields = ("user__phone", "address")
    raw_id_fields = ("user",)
