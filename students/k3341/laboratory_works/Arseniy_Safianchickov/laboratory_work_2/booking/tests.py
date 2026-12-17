from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Listing, Reservation, Review


class HotelWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("hotel_demo", verbosity=0)
        cls.room = Listing.objects.get(room__number="101")
        cls.staff = get_user_model().objects.create_superuser("staff", password="Staff-Test-3092!")

    def signup(self, username):
        response = self.client.post(reverse("signup"), {
            "username": username, "first_name": "Иван", "last_name": "Соколов",
            "passport_number": f"TEST-{username}", "home_city": "Псков",
            "password1": "Private-Test-4571!", "password2": "Private-Test-4571!",
        })
        self.assertRedirects(response, reverse("catalog"))

    def test_booking_permissions_cancel_and_checkout_review(self):
        today = timezone.localdate()
        end = today + timedelta(days=3)
        reserve = reverse("reserve", args=[self.room.pk])
        self.assertEqual(self.client.get(reserve).status_code, 302)
        self.signup("visitor")
        booking = {"arrival": today.isoformat(), "departure": end.isoformat()}
        self.assertRedirects(self.client.post(reserve, booking), reverse("reservations"))
        item = Reservation.objects.get(listing=self.room)
        edit = reverse("edit_reservation", args=[item.pk])
        cancel = reverse("cancel_reservation", args=[item.pk])
        review = reverse("review", args=[item.pk])
        self.assertEqual(self.client.get(review).status_code, 404)
        self.assertNotContains(self.client.get(reverse("catalog")), "Заселение и выезд")

        self.signup("other")
        self.assertEqual(self.client.post(edit, booking).status_code, 404)
        self.assertEqual(self.client.post(cancel).status_code, 404)
        self.assertContains(self.client.post(reserve, booking), "Номер занят")

        self.client.force_login(item.account.user)
        self.assertRedirects(self.client.post(cancel), reverse("reservations"))
        self.assertRedirects(self.client.post(reserve, booking), reverse("reservations"))
        item = Reservation.objects.get(listing=self.room)
        booking["departure"] = (end + timedelta(days=1)).isoformat()
        self.assertRedirects(self.client.post(reverse("edit_reservation", args=[item.pk]), booking), reverse("reservations"))
        item.refresh_from_db()
        self.assertEqual(item.departure.isoformat(), booking["departure"])

        self.client.force_login(self.staff)
        admin = reverse("admin:booking_reservation_changelist")
        self.assertContains(self.client.get(reverse("catalog")), "Заселение и выезд")
        self.assertNotContains(self.client.get(reverse("room", args=[self.room.pk])), "Забронировать")
        self.assertEqual(self.client.post(admin, {"action": "check_in", "_selected_action": item.pk}).status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.stay.check_in, today)
        stays = self.client.get(reverse("stay-list")).json()
        self.assertIn(item.stay_id, [stay["id"] for stay in stays])
        report = self.client.get(reverse("quarterly"), {"quarter": (today.month - 1) // 3 + 1}).json()
        room = next(row for row in report["rooms"] if row["id"] == self.room.room_id)
        self.assertEqual(room["guest_count"], 1)
        self.assertEqual(self.client.post(reverse("stay-list"), {}).status_code, 405)
        self.assertContains(self.client.get(reverse("guests")), "Иван Соколов")
        tomorrow = today + timedelta(days=1)
        with patch("django.utils.timezone.localdate", return_value=tomorrow):
            self.assertEqual(self.client.post(admin, {"action": "check_out", "_selected_action": item.pk}).status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.stay.check_out, tomorrow)

        self.client.force_login(item.account.user)
        for name in ("stay-list", "quarterly"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403)
        self.assertContains(self.client.get(reverse("guests")), "Иван С.")
        self.assertNotContains(self.client.get(reverse("guests")), "Иван Соколов")
        review = reverse("review", args=[item.pk])
        self.assertContains(self.client.post(review, {"rating": 11, "text": "Отзыв"}), "10")
        self.assertRedirects(
            self.client.post(review, {"rating": 9, "text": "Удобный номер."}),
            reverse("room", args=[self.room.pk]),
        )
        self.client.post(review, {"rating": 8, "text": "Повтор"})
        self.assertEqual(Review.objects.filter(reservation=item).count(), 1)
        self.assertContains(self.client.get(reverse("room", args=[self.room.pk])), "Удобный номер.")

    def test_catalog_pagination_search_and_filter(self):
        catalog = reverse("catalog")
        self.assertContains(self.client.get(catalog), "Страница 1 из 2")
        response = self.client.get(catalog, {"q": "Wi-Fi"})
        self.assertContains(response, "q=Wi-Fi&amp;page=2")
        response = self.client.get(catalog, {"q": "Литейный", "capacity": "3"})
        self.assertContains(response, "Номер 203")
        self.assertNotContains(response, "Номер 103")
        self.assertNotContains(response, "Номер 202")

    def test_guest_table_period_and_hotel_filter(self):
        guests = reverse("guests")
        self.assertEqual(self.client.get(guests).status_code, 302)
        self.client.force_login(self.staff)
        self.assertRedirects(self.client.get(reverse("reservations")), guests)
        item = Reservation.objects.get()
        stay = item.stay
        start = timezone.localdate() - timedelta(days=29)
        stay.check_in = start - timedelta(days=2)
        stay.check_out = start
        stay.save()
        self.assertNotContains(self.client.get(guests), "Анна Демина")
        stay.check_out = start + timedelta(days=1)
        stay.save()
        self.assertContains(self.client.get(guests, {"hotel": item.listing.hotel_id}), "Анна Демина")
        other = Listing.objects.exclude(hotel=item.listing.hotel).first()
        self.assertNotContains(self.client.get(guests, {"hotel": other.hotel_id}), "Анна Демина")

    def test_overdue_stay_blocks_same_day_booking_until_checkout(self):
        item = Reservation.objects.get()
        stay = item.stay
        stay.check_out = None
        stay.save()
        self.signup("next_guest")
        reserve = reverse("reserve", args=[item.listing_id])
        today = timezone.localdate()
        dates = {"arrival": today, "departure": today + timedelta(days=1)}
        self.assertContains(self.client.post(reserve, dates), "Номер занят")
        stay.check_out = today
        stay.save()
        self.assertRedirects(self.client.post(reserve, dates), reverse("reservations"))
