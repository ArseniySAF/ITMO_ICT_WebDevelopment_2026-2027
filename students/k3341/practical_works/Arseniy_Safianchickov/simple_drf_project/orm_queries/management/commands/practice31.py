import json
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError
from django.db.models import Count, Max, Min, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from project_first_app.models import Car, DriverLicense, Owner, Ownership


CARS = [
    ("Toyota", "Corolla", "красный"),
    ("Kia", "Rio", "белый"),
    ("Toyota", "Camry", "красный"),
    ("Ford", "Focus", "синий"),
    ("Lada", "Vesta", "чёрный"),
]
OWNERS = [
    ("Олег", "Соколов", 2009, [(0, 2010, 2014), (1, 2018, 2021)]),
    ("Олег", "Петров", 2010, [(2, 2010, 2016)]),
    ("Анна", "Волкова", 2015, [(0, 2020, 2024), (3, 2021, None)]),
    ("Ирина", "Орлова", 2008, [(1, 2012, 2016), (4, 2022, None)]),
    ("Максим", "Кузнецов", 2010, [(4, 2010, 2019)]),
    ("Вера", "Смирнова", 2013, [(2, 2018, None), (3, 2014, 2020)]),
]
OWNER_FIELDS = ("id", "first_name", "last_name")
CAR_FIELDS = ("plate", "brand", "model", "color")


def seed_data():
    cars = [
        Car.objects.get_or_create(
            plate=f"DEMO-{index:02}", defaults={"brand": brand, "model": model, "color": color}
        )[0]
        for index, (brand, model, color) in enumerate(CARS, 1)
    ]
    owners = []
    for index, (first, last, license_year, holdings) in enumerate(OWNERS, 1):
        birth_date = date(license_year - 20, 1, index)
        owner, _ = Owner.objects.get_or_create(
            username=f"owner{index:02}", first_name=first, last_name=last, birth_date=birth_date,
            defaults={"password": "!"},
        )
        DriverLicense.objects.get_or_create(
            owner=owner, number=f"PR31-{index:02}",
            defaults={"category": "B", "issued_on": date(license_year, 2, index)},
        )
        for car_index, start, end in holdings:
            period, created = Ownership.objects.get_or_create(
                owner=owner, car=cars[car_index], starts_on=date(start, 6, 1),
                defaults={"ends_on": date(end, 12, 31) if end else None},
            )
            if created:
                period.full_clean()
        owners.append(owner.pk)
    return owners, [car.pk for car in cars]


class Command(BaseCommand):
    help = "Заполнить данные практики 3.1 и вывести результаты запросов Django ORM."

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            owner_ids, car_ids = seed_data()
        except (IntegrityError, ValidationError) as error:
            raise CommandError("Демо-данные конфликтуют с существующими записями. Изменения отменены.") from error
        owners = Owner.objects.filter(pk__in=owner_ids)
        cars = Car.objects.filter(pk__in=car_ids)
        licenses = DriverLicense.objects.filter(owner__in=owners)
        owner_id = owners.order_by("?").values_list("pk", flat=True).first()
        license = DriverLicense.objects.filter(owner_id=owner_id).earliest("issued_on", "pk")

        result = {
            "created": [
                {
                    "owner": f"{owner.first_name} {owner.last_name}",
                    "license": owner.licenses.first().number,
                    "cars": list(owner.cars.order_by("plate").values_list("plate", flat=True)),
                }
                for owner in owners.order_by("pk")
            ],
            "toyota": list(cars.filter(brand="Toyota").order_by("plate").values(*CAR_FIELDS)),
            "owners_named_oleg": list(owners.filter(first_name="Олег").order_by("pk").values(*OWNER_FIELDS)),
            "random_owner_license": {"owner_id": owner_id, "number": license.number, "issued_on": license.issued_on},
            "red_car_owners": list(owners.filter(cars__color="красный").distinct().order_by("pk").values(*OWNER_FIELDS)),
            "started_in_2010": list(owners.filter(ownerships__starts_on__year=2010).distinct().order_by("pk").values(*OWNER_FIELDS)),
            "oldest_license": licenses.aggregate(day=Min("issued_on"))["day"],
            "latest_corolla_ownership": Ownership.objects.filter(
                owner__in=owners, car__in=cars.filter(model="Corolla"), starts_on__lte=timezone.localdate()
            ).aggregate(day=Max(Coalesce("ends_on", Value(timezone.localdate()))))["day"],
            "cars_per_owner": list(owners.annotate(
                car_count=Count("cars", distinct=True)
            ).order_by("pk").values(*OWNER_FIELDS, "car_count")),
            "cars_per_brand": list(cars.values("brand").annotate(car_count=Count("pk")).order_by("brand")),
            "owners_by_license_date": list(owners.annotate(
                issued_on=Min("licenses__issued_on")
            ).order_by("issued_on", "pk").values(*OWNER_FIELDS, "issued_on")),
        }
        self.stdout.write(json.dumps(result, ensure_ascii=False, indent=2, default=str))
