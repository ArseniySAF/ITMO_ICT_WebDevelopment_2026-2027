import json
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APITestCase

from .models import Car, DriverLicense, Owner, Ownership, SkillOfWarrior


class QueryPracticeTests(TestCase):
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


class RestPracticeTests(APITestCase):
    fixtures = ["warriors_demo"]

    def test_skill_list_and_creation(self):
        path = "/api/skills/"
        self.assertEqual(self.client.get(path).status_code, 200)
        created = self.client.post(path, {"title": "Сетевые запросы"}, format="json")
        self.assertEqual(created.status_code, 201)
        duplicate = self.client.post(path, {"title": "Сетевые запросы"}, format="json")
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn(created.json(), self.client.get(path).json())

    def test_nested_lists_and_warrior_detail(self):
        professions = self.client.get("/api/warriors/professions/").json()
        skills = self.client.get("/api/warriors/skills/").json()
        detail = self.client.get("/api/warriors/1/")
        self.assertEqual(len(professions), 2)
        self.assertEqual(len(skills), 2)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(professions[0]["profession"]["title"], "Разработчик")
        self.assertEqual(detail.json()["profession"], professions[0]["profession"])
        self.assertEqual(detail.json()["skills"], skills[0]["skills"])
        self.assertEqual(skills[0]["skills"][0]["skill"]["title"], "Python")
        self.assertEqual(skills[0]["skills"][0]["level"], 5)

    def test_edit_then_delete_warrior(self):
        path = "/api/warriors/1/"
        update = self.client.patch(path, {
            "level": 9, "skills": [{"skill": 2, "level": 7}],
        }, format="json")
        self.assertEqual(update.status_code, 200, update.content)
        duplicate = self.client.patch(path, {
            "skills": [{"skill": 2, "level": 3}, {"skill": 2, "level": 4}],
        }, format="json")
        self.assertEqual(duplicate.status_code, 400)
        detail = self.client.get(path).json()
        self.assertEqual(detail["level"], 9)
        self.assertEqual(len(detail["skills"]), 1)
        self.assertEqual(detail["skills"][0]["level"], 7)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertFalse(SkillOfWarrior.objects.filter(warrior_id=1).exists())
