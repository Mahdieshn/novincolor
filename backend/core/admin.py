from django.contrib import admin

from .models import City, Province


@admin.register(Province)
class ProvinceAdmin(admin.ModelAdmin):
    list_display = ["name", "cities_count"]
    search_fields = ["name"]

    @admin.display(description="تعداد شهرها")
    def cities_count(self, obj):
        return obj.cities.count()


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ["name", "province"]
    list_filter = ["province"]
    search_fields = ["name"]
    list_select_related = ["province"]
