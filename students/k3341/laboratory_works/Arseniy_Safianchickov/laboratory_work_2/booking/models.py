from django.conf import settings
from django.db import models
from django.db.models import F, Q

from hotel.models import Guest, Room, Stay


class Hotel(models.Model):
    name = models.CharField("название", max_length=120, unique=True)
    owner = models.CharField("владелец", max_length=120)
    address = models.CharField("адрес", max_length=180)
    description = models.TextField("описание")

    def __str__(self):
        return self.name


class Listing(models.Model):
    hotel = models.ForeignKey(Hotel, on_delete=models.PROTECT)
    room = models.OneToOneField(Room, on_delete=models.PROTECT)
    amenities = models.CharField("удобства", max_length=250)

    def __str__(self):
        return f"{self.hotel} · {self.room.number}"


class GuestAccount(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    guest = models.OneToOneField(Guest, on_delete=models.PROTECT)


class Reservation(models.Model):
    account = models.ForeignKey(GuestAccount, on_delete=models.PROTECT)
    listing = models.ForeignKey(Listing, on_delete=models.PROTECT)
    arrival = models.DateField("заезд")
    departure = models.DateField("выезд")
    stay = models.OneToOneField(Stay, on_delete=models.PROTECT, null=True, blank=True)

    class Meta:
        ordering = ["-arrival", "-pk"]
        constraints = [
            models.CheckConstraint(condition=Q(departure__gt=F("arrival")), name="reservation_dates_in_order"),
        ]

    @property
    def status(self):
        if self.stay_id is None:
            return "Забронирован"
        return "Выезд оформлен" if self.stay.check_out else "Гость заселён"


class Review(models.Model):
    reservation = models.OneToOneField(Reservation, on_delete=models.PROTECT)
    rating = models.PositiveSmallIntegerField("оценка")
    text = models.TextField("отзыв", max_length=2000)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(rating__range=(1, 10)), name="review_rating_range"),
        ]
