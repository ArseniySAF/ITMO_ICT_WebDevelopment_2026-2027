from rest_framework.test import APITestCase

from .models import SkillOfWarrior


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
