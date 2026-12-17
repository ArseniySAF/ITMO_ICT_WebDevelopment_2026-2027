from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from hotel.models import City, Floor, Guest, Room, RoomRate, RoomType, Stay

from booking.models import GuestAccount, Hotel, Listing, Reservation, Review


class Command(BaseCommand):
    help = "Добавить демонстрационные отели, номера, проживание и отзыв."

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()
        floor, _ = Floor.objects.get_or_create(number=1)
        hotels = [
            Hotel.objects.get_or_create(name=name, defaults={
                "owner": owner, "address": address, "description": description,
            })[0]
            for name, owner, address, description in (
                ("Северный берег", "ООО Северный берег", "Санкт-Петербург, Морская наб., 18",
                 "Небольшой отель у залива с завтраками и тихим внутренним двором."),
                ("Литейный двор", "ООО Литейный двор", "Санкт-Петербург, Литейный пр., 32",
                 "Городской отель рядом с музеями и кофейнями Литейного проспекта."),
            )
        ]
        types = []
        for capacity, name, rate in (
            (1, "Одноместный", 3400), (2, "Двухместный", 5200), (3, "Семейный", 7100),
        ):
            room_type, _ = RoomType.objects.get_or_create(capacity=capacity, defaults={"name": name})
            RoomRate.objects.get_or_create(
                room_type=room_type, starts_on=date(2025, 1, 1), defaults={"daily_rate": rate},
            )
            types.append(room_type)

        listings = []
        for number, hotel, room_type, amenities in (
            ("101", hotels[0], types[0], "Wi-Fi, душ, рабочий стол"),
            ("102", hotels[0], types[1], "Wi-Fi, завтрак, вид на залив"),
            ("103", hotels[0], types[2], "Wi-Fi, мини-кухня, детская кроватка"),
            ("104", hotels[0], types[1], "Wi-Fi, ванна, кондиционер"),
            ("201", hotels[1], types[0], "Wi-Fi, душ, рабочий стол"),
            ("202", hotels[1], types[1], "Wi-Fi, завтрак, кондиционер"),
            ("203", hotels[1], types[2], "Wi-Fi, мини-кухня, диван"),
            ("204", hotels[1], types[1], "Wi-Fi, ванна, вид во двор"),
        ):
            room, _ = Room.objects.get_or_create(
                number=number, defaults={"floor": floor, "room_type": room_type, "phone": f"10-{number}"},
            )
            listing, _ = Listing.objects.get_or_create(
                room=room, defaults={"hotel": hotel, "amenities": amenities},
            )
            listings.append(listing)

        city, _ = City.objects.get_or_create(name="Псков")
        guest, _ = Guest.objects.get_or_create(passport_number="DEMO-HOTEL-01", defaults={
            "first_name": "Анна", "last_name": "Демина", "home_city": city,
        })
        user, created = get_user_model().objects.get_or_create(username="demo_completed_guest", defaults={
            "first_name": guest.first_name, "last_name": guest.last_name,
        })
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        account, _ = GuestAccount.objects.get_or_create(user=user, defaults={"guest": guest})
        if not account.reservation_set.exists():
            arrival, departure = today - timedelta(days=8), today - timedelta(days=5)
            listing = listings[1]
            stay = Stay.objects.create(
                guest=guest, room=listing.room, arrival_city=city, check_in=arrival, check_out=departure,
            )
            reservation = Reservation.objects.create(
                account=account, listing=listing, stay=stay, arrival=arrival, departure=departure,
            )
            Review.objects.create(
                reservation=reservation, rating=9, text="Понравились вид на залив и завтрак.",
            )
        self.stdout.write(self.style.SUCCESS("Демонстрационные записи доступны в каталоге."))
