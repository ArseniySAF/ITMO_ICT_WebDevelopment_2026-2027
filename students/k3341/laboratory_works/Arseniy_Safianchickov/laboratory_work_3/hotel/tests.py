from concurrent.futures import ThreadPoolExecutor
from datetime import date
from secrets import token_urlsafe
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase, APITransactionTestCase

from . import models


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class HotelAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_password = token_urlsafe(27)
        cls.admin = get_user_model().objects.create_user(
            username="reception", password=cls.admin_password, is_staff=True
        )
        cls.floor = models.Floor.objects.create(number=1)
        cls.other_floor = models.Floor.objects.create(number=2)
        single = models.RoomType.objects.create(name="Одноместный", capacity=1)
        double = models.RoomType.objects.create(name="Двухместный", capacity=2)
        cls.room = models.Room.objects.create(
            number="101", floor=cls.floor, room_type=double, phone="101"
        )
        cls.empty_room = models.Room.objects.create(
            number="102", floor=cls.floor, room_type=single, phone="102"
        )
        cls.other_room = models.Room.objects.create(
            number="201", floor=cls.other_floor, room_type=single, phone="201"
        )
        models.RoomRate.objects.create(room_type=single, starts_on="2026-03-01", daily_rate="80.00")
        cls.rate = models.RoomRate.objects.create(
            room_type=double, starts_on="2026-03-01", daily_rate="100.00"
        )
        models.RoomRate.objects.create(room_type=double, starts_on="2026-04-02", daily_rate="200.00")
        cls.city = models.City.objects.create(name="Москва")
        cls.home_city = models.City.objects.create(name="Тверь")
        cls.guests = [
            models.Guest.objects.create(
                first_name=name, last_name="Тестов", passport_number=f"TEST-{i}",
                home_city=cls.home_city,
            )
            for i, name in enumerate(("Анна", "Борис", "Вера", "Глеб"))
        ]

    def setUp(self):
        self.client.force_authenticate(self.admin)
        today = patch("django.utils.timezone.localdate", return_value=date(2026, 6, 20))
        today.start()
        self.addCleanup(today.stop)

    def call(self, method, path, expected, data=None):
        request = getattr(self.client, method)
        response = request(path, data=data, format="json")
        self.assertEqual(response.status_code, expected, response.content)
        return response.json() if response.content else None

    def stay(self, guest, start, end=None, *, room=None, city=None, expected=201):
        return self.call("post", "/api/stays/", expected, {
            "room": (room or self.room).id,
            "guest": guest.id,
            "arrival_city": (city or self.city).id,
            "check_in": start,
            "check_out": end,
        })

    def test_cors_preflight(self):
        for path in ("/auth/token/login/", "/api/guests/"):
            for origin in ("http://127.0.0.1:5173", "http://localhost:5173", "https://example.org"):
                response = self.client.options(
                    path, HTTP_ORIGIN=origin, HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
                    HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization,content-type",
                )
                self.assertEqual(response.status_code, 200)
                expected = None if origin == "https://example.org" else origin
                self.assertEqual(response.get("Access-Control-Allow-Origin"), expected)

    def test_registration_login_current_user_and_permissions(self):
        self.client.force_authenticate(user=None)
        self.call("get", "/api/guests/", 401)
        credentials = {"username": "visitor", "password": token_urlsafe(27)}
        self.call("post", "/auth/users/", 201, credentials)
        token = self.call("post", "/auth/token/login/", 200, credentials)["auth_token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.assertEqual(self.call("get", "/auth/users/me/", 200)["username"], "visitor")
        self.call("get", "/api/guests/", 403)
        self.call("post", "/auth/token/logout/", 204)
        self.call("get", "/auth/users/me/", 401)

        token = self.call("post", "/auth/token/login/", 200, {
            "username": "reception", "password": self.admin_password,
        })["auth_token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        self.call("get", "/api/guests/", 200)

    def test_profile_update_and_password_change(self):
        self.client.force_authenticate(user=None)
        credentials = {"username": "visitor", "password": token_urlsafe(27)}
        self.call("post", "/auth/users/", 201, credentials)
        token = self.call("post", "/auth/token/login/", 200, credentials)["auth_token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        profile = self.call("patch", "/auth/users/me/", 200, {
            "email": "visitor@example.org", "is_staff": True,
        })
        self.assertEqual(profile["email"], "visitor@example.org")
        self.assertFalse(profile["is_staff"])
        self.call("get", "/api/guests/", 403)
        password = token_urlsafe(27)
        self.call("post", "/auth/users/set_password/", 400, {
            "current_password": "wrong", "new_password": password,
        })
        self.call("post", "/auth/users/set_password/", 204, {
            "current_password": credentials["password"], "new_password": password,
        })
        self.call("get", "/auth/users/me/", 401)
        self.call("post", "/auth/token/login/", 400, credentials)
        self.call("post", "/auth/token/login/", 200, {**credentials, "password": password})

    def test_crud_and_protected_references(self):
        city = self.call("post", "/api/cities/", 201, {"name": "Псков"})
        url = f"/api/cities/{city['id']}/"
        self.call("get", url, 200)
        self.assertEqual(self.call("put", url, 200, {"name": "Выборг"})["name"], "Выборг")
        self.assertEqual(self.call("patch", url, 200, {"name": "Тула"})["name"], "Тула")
        self.call("delete", url, 204)
        self.call("get", url, 404)
        self.call("delete", f"/api/floors/{self.floor.id}/", 409)
        self.call("post", "/api/room-types/", 400, {"name": "Четырёхместный", "capacity": 4})

    def test_capacity_and_adjacent_stays(self):
        anna, boris, vera, gleb = self.guests
        self.stay(anna, "2026-04-01", "2026-04-03")
        self.stay(boris, "2026-04-03", "2026-04-05")
        self.stay(vera, "2026-04-01", "2026-04-05")
        self.stay(gleb, "2026-04-02", expected=400)
        duplicate = self.stay(anna, "2026-04-02", room=self.empty_room, expected=400)
        self.assertIn("guest", duplicate)
        adjacent = self.stay(anna, "2026-04-03", room=self.empty_room)
        url = f"/api/stays/{adjacent['id']}/"
        self.call("patch", url, 400, {"check_out": "2026-04-03"})
        self.call("patch", url, 200, {"check_out": "2026-04-06"})
        self.stay(gleb, "2026-04-06", room=self.empty_room)

    def test_guest_queries_nested_relations_and_quarterly_report(self):
        anna, boris, vera, _ = self.guests
        self.stay(anna, "2026-03-30", "2026-04-03")
        self.stay(boris, "2026-04-02", "2026-04-04")
        self.stay(anna, "2026-05-01", "2026-05-02")
        self.stay(vera, "2026-04-03", "2026-04-05", room=self.other_room, city=self.home_city)

        floor = self.call("get", f"/api/floors/{self.floor.id}/", 200)
        self.assertEqual([entry["number"] for entry in floor["rooms"]], ["101", "102"])
        room = self.call("get", f"/api/rooms/{self.room.id}/", 200)
        self.assertCountEqual([entry["id"] for entry in room["guests"]], [anna.id, boris.id])
        self.assertNotIn("passport_number", room["guests"][0])

        in_room = self.call("get", f"/api/rooms/{self.room.id}/guests/", 200, {
            "date_from": "2026-04-03", "date_to": "2026-04-03",
        })
        self.assertEqual([guest["id"] for guest in in_room], [boris.id])
        arrivals = self.call("get", "/api/reports/arrivals/", 200, {"city": self.city.id})
        self.assertEqual(arrivals["guest_count"], 2)
        free = self.call("get", "/api/reports/free-rooms/", 200, {"date": "2026-04-02"})
        self.assertEqual(free["free_count"], 2)
        self.assertEqual([entry["number"] for entry in free["rooms"]], ["102", "201"])
        co_guests = self.call("get", "/api/reports/co-guests/", 200, {
            "guest": anna.id, "date_from": "2026-04-01", "date_to": "2026-04-05",
        })
        self.assertEqual([guest["id"] for guest in co_guests], [boris.id])
        self.assertEqual(co_guests[0]["home_city"]["name"], "Тверь")

        report = self.call("get", "/api/reports/quarterly/", 200, {"quarter": 2})
        self.assertEqual(report["total_revenue"], "860.00")
        self.assertEqual(
            [(room["number"], room["guest_count"], room["revenue"]) for room in report["rooms"]],
            [("101", 2, "700.00"), ("102", 0, "0.00"), ("201", 1, "160.00")],
        )
        self.assertEqual([floor["room_count"] for floor in report["floors"]], [2, 1])

    def test_open_stays_and_rate_history(self):
        anna, boris, *_ = self.guests
        self.stay(anna, "2026-06-19")
        self.stay(boris, "2026-06-20")
        co_guests = self.call("get", "/api/reports/co-guests/", 200, {
            "guest": anna.id, "date_from": "2026-06-20", "date_to": "2026-06-20",
        })
        self.assertEqual([guest["id"] for guest in co_guests], [boris.id])
        future_guests = self.call("get", "/api/reports/co-guests/", 200, {
            "guest": anna.id, "date_from": "2026-06-21", "date_to": "2026-06-21",
        })
        self.assertEqual(future_guests, [])
        self.call("get", "/api/reports/free-rooms/", 400, {"date": "2026-06-21"})
        report = self.call("get", "/api/reports/quarterly/", 200, {"quarter": 2})
        self.assertEqual(report["rooms"][0]["guest_count"], 2)
        self.assertEqual(report["total_revenue"], "200.00")
        future = self.call("get", "/api/reports/quarterly/", 200, {"quarter": 3})
        self.assertEqual(future["total_revenue"], "0.00")
        self.assertTrue(all(room["guest_count"] == 0 for room in future["rooms"]))

        body = {"room_type": self.room.room_type_id, "starts_on": "2026-06-19", "daily_rate": "250.00"}
        self.call("post", "/api/room-rates/", 400, body)
        body["starts_on"] = "2026-06-21"
        self.call("post", "/api/room-rates/", 201, body)
        used_rate = self.room.room_type.rates.get(starts_on="2026-04-02")
        rate_url = f"/api/room-rates/{used_rate.id}/"
        self.call("patch", rate_url, 400, {"daily_rate": "201.00"})
        self.call("delete", rate_url, 400)
        self.call("patch", f"/api/rooms/{self.room.id}/", 400, {"floor": self.other_floor.id})

    def test_cleaning_history_rescheduling_and_dismissal(self):
        self.stay(self.guests[0], "2026-04-05", "2026-04-08")
        employee = self.call("post", "/api/employees/", 201, {
            "first_name": "Ирина", "last_name": "Климова", "hired_on": "2026-04-01",
        })
        assignment = self.call("post", "/api/cleaning-assignments/", 201, {
            "employee": employee["id"], "floor": self.floor.id,
            "starts_on": "2026-04-01", "weekday": 1,
        })
        self.call("post", "/api/cleaning-assignments/", 201, {
            "employee": employee["id"], "floor": self.other_floor.id,
            "starts_on": "2026-04-01", "weekday": 2,
        })
        schedule_url = f"/api/cleaning-assignments/{assignment['id']}/"
        cleaning = {"assignment": assignment["id"], "room": self.room.id, "cleaned_on": "2026-04-06"}
        self.call("post", "/api/room-cleanings/", 201, cleaning)
        self.call("post", "/api/room-cleanings/", 400, cleaning)
        self.call("post", "/api/room-cleanings/", 400, {**cleaning, "room": self.other_room.id})
        self.call("post", "/api/room-cleanings/", 400, {**cleaning, "cleaned_on": "2026-04-07"})
        self.call("patch", schedule_url, 400, {"floor": self.other_floor.id})
        change = {"floor": self.other_floor.id, "weekday": 2, "starts_on": "2026-04-13"}
        self.call("post", schedule_url + "reschedule/", 400, change)
        self.assertIsNone(self.call("get", schedule_url, 200)["ends_on"])

        change["weekday"] = 1
        replacement = self.call("post", schedule_url + "reschedule/", 201, change)
        self.assertEqual(self.call("get", schedule_url, 200)["ends_on"], "2026-04-13")
        self.call("post", "/api/room-cleanings/", 400, {**cleaning, "cleaned_on": "2026-04-13"})
        employee_url = f"/api/employees/{employee['id']}/"
        self.call("patch", employee_url, 400, {"dismissed_on": "2026-04-05"})
        self.call("patch", employee_url, 200, {"dismissed_on": "2026-04-20"})
        replacement_url = f"/api/cleaning-assignments/{replacement['id']}/"
        self.assertEqual(self.call("get", replacement_url, 200)["ends_on"], "2026-04-20")

        results = self.call("get", "/api/reports/cleaners/", 200, {
            "guest": self.guests[0].id, "weekday": 1, "date_from": "2026-04-06", "date_to": "2026-04-06",
        })
        self.assertEqual([(row["cleaned_on"], row["employee"]["id"]) for row in results], [
            ("2026-04-06", employee["id"])
        ])
        self.call("get", "/api/reports/cleaners/", 400, {"guest": self.guests[0].id, "weekday": 8})
        self.call("delete", schedule_url, 409)


class ConcurrentStayTests(APITransactionTestCase):
    def test_only_one_client_can_take_last_place(self):
        admin = get_user_model().objects.create(username="reception", is_staff=True)
        floor = models.Floor.objects.create(number=1)
        room_type = models.RoomType.objects.create(name="Одноместный", capacity=1)
        room = models.Room.objects.create(number="101", floor=floor, room_type=room_type, phone="101")
        city = models.City.objects.create(name="Тверь")
        models.RoomRate.objects.create(room_type=room_type, starts_on="2026-04-01", daily_rate="100.00")
        guest_ids = [
            models.Guest.objects.create(
                first_name="Гость", last_name="Тестов", passport_number=f"TEST-{i}", home_city=city
            ).id
            for i in range(2)
        ]
        start = Barrier(2, timeout=10)

        def request(guest_id):
            client = APIClient()
            client.force_authenticate(admin)
            try:
                start.wait()
                return client.post("/api/stays/", {
                    "guest": guest_id, "room": room.id, "arrival_city": city.id,
                    "check_in": "2026-04-05",
                }, format="json").status_code
            finally:
                connections.close_all()

        with patch("django.utils.timezone.localdate", return_value=date(2026, 6, 20)):
            with ThreadPoolExecutor(max_workers=2) as executor:
                self.assertCountEqual(list(executor.map(request, guest_ids)), [201, 400])
        self.assertEqual(models.Stay.objects.count(), 1)
