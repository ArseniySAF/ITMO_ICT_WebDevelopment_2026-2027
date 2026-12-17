from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Car(models.Model):
    plate = models.CharField("госномер", max_length=15, unique=True)
    brand = models.CharField("марка", max_length=20)
    model = models.CharField("модель", max_length=20)
    color = models.CharField("цвет", max_length=30, blank=True)

    def __str__(self):
        return f"{self.brand} {self.model} · {self.plate}"


class Owner(AbstractUser):
    first_name = models.CharField("имя", max_length=30)
    last_name = models.CharField("фамилия", max_length=30)
    birth_date = models.DateField("дата рождения", null=True, blank=True)
    passport_number = models.CharField("номер паспорта", max_length=32, unique=True, null=True, blank=True)
    address = models.CharField("домашний адрес", max_length=200, blank=True)
    nationality = models.CharField("национальность", max_length=100, blank=True)
    cars = models.ManyToManyField(Car, through="Ownership", related_name="owners")

    def __str__(self):
        return self.get_full_name() or self.username


class DriverLicense(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name="licenses")
    number = models.CharField("номер удостоверения", max_length=10, unique=True)
    category = models.CharField(
        "категория", max_length=10,
        choices=[(value, value) for value in ("A", "A1", "B", "B1", "BE", "C", "C1", "CE", "D", "D1", "DE", "M")],
    )
    issued_on = models.DateField("дата выдачи")

    def __str__(self):
        return self.number


class Ownership(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name="ownerships")
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="ownerships")
    starts_on = models.DateField("начало владения")
    ends_on = models.DateField("конец владения", null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "car", "starts_on"], name="ownership_start_unique"),
            models.CheckConstraint(
                condition=Q(ends_on__isnull=True) | Q(ends_on__gt=F("starts_on")),
                name="ownership_dates_in_order",
            ),
        ]

    def clean(self):
        super().clean()
        if not self.car_id or not self.starts_on:
            return
        periods = Ownership.objects.filter(car_id=self.car_id).exclude(pk=self.pk).filter(
            Q(ends_on__isnull=True) | Q(ends_on__gt=self.starts_on),
        )
        if self.ends_on:
            periods = periods.filter(starts_on__lt=self.ends_on)
        if periods.exists():
            raise ValidationError("У этого автомобиля уже есть владелец в указанный период.")

    def __str__(self):
        return f"{self.owner} · {self.car}"
