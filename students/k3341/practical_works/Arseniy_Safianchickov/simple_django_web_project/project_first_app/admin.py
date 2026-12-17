from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import OwnerForm
from .models import Car, DriverLicense, Owner, Ownership


@admin.register(Owner)
class OwnerAdmin(UserAdmin):
    add_form = OwnerForm
    profile_fields = ("birth_date", "passport_number", "address", "nationality")
    fieldsets = (*UserAdmin.fieldsets, ("Данные автовладельца", {"fields": profile_fields}))
    add_fieldsets = (
        (None, {"fields": ("username", "password1", "password2", "first_name", "last_name", *profile_fields)}),
    )
    search_fields = (*UserAdmin.search_fields, "passport_number")


admin.site.register([Car, DriverLicense, Ownership])
