import json
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Car, DriverLicense, Owner, Ownership


class QueryPracticeTests(TestCase):
    def test_conflict_rolls_back_seed(self):
        Owner.objects.create_user(username="owner02", first_name="Иван", last_name="Иванов")
        with self.assertRaises(CommandError):
            call_command("practice31")
        self.assertEqual(Owner.objects.count(), 1)
        self.assertFalse(Car.objects.exists())

    def test_seed_and_all_queries(self):
        for _ in range(2):
            output = StringIO()
            call_command("practice31", stdout=output)
        data = json.loads(output.getvalue())
        self.assertEqual((Owner.objects.count(), Car.objects.count(), DriverLicense.objects.count()), (6, 5, 6))
        self.assertEqual(Ownership.objects.count(), 10)
        self.assertTrue(all(1 <= len(entry["cars"]) <= 3 for entry in data["created"]))
        self.assertCountEqual([row["model"] for row in data["toyota"]], ["Corolla", "Camry"])
        self.assertEqual(len(data["owners_named_oleg"]), 2)
        self.assertTrue(DriverLicense.objects.filter(owner_id=data["random_owner_license"]["owner_id"]).exists())
        self.assertEqual(len(data["red_car_owners"]), 4)
        self.assertEqual(len(data["started_in_2010"]), 3)
        self.assertEqual(data["oldest_license"], "2008-02-04")
        self.assertEqual(data["latest_corolla_ownership"], "2024-12-31")
        self.assertEqual([row["car_count"] for row in data["cars_per_owner"]], [2, 1, 2, 2, 1, 2])
        self.assertEqual({row["brand"]: row["car_count"] for row in data["cars_per_brand"]}, {
            "Toyota": 2, "Kia": 1, "Ford": 1, "Lada": 1,
        })
        dates = [row["issued_on"] for row in data["owners_by_license_date"]]
        self.assertEqual(len(dates), 6)
        self.assertEqual(dates, sorted(dates))


class SharedPracticeTests(TestCase):
    fixtures = ["owners_demo"]

    def test_queries_use_existing_cars(self):
        Car.objects.filter(plate="DEMO-01").update(color="зелёный")
        output = StringIO()
        call_command("practice31", stdout=output)
        self.assertEqual(json.loads(output.getvalue())["toyota"][0]["color"], "зелёный")
        self.assertEqual((Owner.objects.count(), Car.objects.count(), Ownership.objects.count()), (8, 10, 16))
