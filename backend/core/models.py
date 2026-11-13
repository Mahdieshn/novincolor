from django.db import models


class Province(models.Model):
    name = models.CharField("نام", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "استان"
        verbose_name_plural = "استان‌ها"

    def __str__(self):
        return self.name


class City(models.Model):
    province = models.ForeignKey(Province, verbose_name="استان", on_delete=models.CASCADE, related_name="cities")
    name = models.CharField("نام", max_length=100)

    class Meta:
        ordering = ["name"]
        verbose_name = "شهر"
        verbose_name_plural = "شهرها"
        constraints = [models.UniqueConstraint(fields=["province", "name"], name="city_unique_in_province")]

    def __str__(self):
        return f"{self.name} ({self.province.name})"
