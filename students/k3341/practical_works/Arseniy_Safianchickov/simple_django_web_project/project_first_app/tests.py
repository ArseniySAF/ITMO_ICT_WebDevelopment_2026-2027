from datetime import date

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .models import Car, Owner, Ownership


class CarPracticeTests(TestCase):
    fixtures = ["owners_demo"]

    def test_owner_form_detail_and_admin(self):
        password = "Strong-Owner-Test-702!"
        response = self.client.post(reverse("owner_add"), {
            "username": "student", "first_name": "Алексей", "last_name": "Соколов",
            "birth_date": "2000-03-16", "passport_number": "TEST-16",
            "address": "Учебная ул., 17", "nationality": "Россия",
            "password1": password, "password2": password,
        })
        owner = Owner.objects.get(username="student")
        url = reverse("owner", args=[owner.pk])
        self.assertRedirects(response, url)
        self.assertTrue(owner.check_password(password))
        self.assertNotContains(self.client.get(url), "TEST-16")
        self.client.force_login(Owner.objects.create_superuser("staff", password=password))
        self.assertContains(self.client.get(url), "TEST-16")
        admin = reverse("admin:project_first_app_owner_change", args=[owner.pk])
        self.assertContains(self.client.get(admin), "Учебная ул., 17")

    def test_car_class_view_crud(self):
        self.assertContains(self.client.get(reverse("cars")), "Toyota Corolla")
        data = {"plate": "TEST-16", "brand": "Volvo", "model": "V40", "color": "чёрный"}
        self.assertEqual(self.client.post(reverse("car_add"), data).status_code, 302)
        self.assertFalse(Car.objects.filter(plate="TEST-16").exists())
        self.client.force_login(Owner.objects.create_superuser("staff", password="Staff-Test-3092!"))
        self.assertRedirects(self.client.post(reverse("car_add"), data), reverse("cars"))
        car = Car.objects.get(plate="TEST-16")
        data["color"] = "зелёный"
        self.assertRedirects(self.client.post(reverse("car_edit", args=[car.pk]), data), reverse("cars"))
        self.assertContains(self.client.get(reverse("car", args=[car.pk])), "зелёный")
        self.assertRedirects(self.client.post(reverse("car_delete", args=[car.pk])), reverse("cars"))
        self.assertFalse(Car.objects.filter(pk=car.pk).exists())

    def test_demo_ownership_and_conflicting_period(self):
        self.assertEqual(Owner.objects.count(), 8)
        self.assertEqual(Car.objects.count(), 10)
        owner = Owner.objects.get(username="owner07")
        self.assertEqual(owner.cars.count(), 3)
        self.assertEqual(owner.licenses.count(), 1)
        self.assertContains(self.client.get(reverse("owner", args=[owner.pk])), "Skoda Rapid")
        with self.assertRaises(ValidationError):
            Ownership(
                owner=Owner.objects.get(username="owner08"), car=Car.objects.get(plate="DEMO-06"),
                starts_on=date(1995, 1, 1), ends_on=date(1995, 3, 1),
            ).full_clean()
