from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from django.utils import timezone

from hotel.models import City, Guest, Room
from hotel.queries import overlapping_stays

from .models import GuestAccount, Reservation, Review


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(label="Имя", max_length=100)
    last_name = forms.CharField(label="Фамилия", max_length=100)
    passport_number = forms.CharField(label="Номер паспорта", max_length=32)
    home_city = forms.CharField(label="Город проживания", max_length=120)

    class Meta(UserCreationForm.Meta):
        fields = ("username", "first_name", "last_name", "passport_number", "home_city")

    def clean_passport_number(self):
        number = self.cleaned_data["passport_number"]
        if Guest.objects.filter(passport_number=number).exists():
            raise forms.ValidationError("Уже есть учётная запись с этим номером.")
        return number

    @transaction.atomic
    def save(self):
        user = super().save()
        city, _ = City.objects.get_or_create(name=self.cleaned_data["home_city"])
        guest = Guest.objects.create(
            first_name=user.first_name, last_name=user.last_name, home_city=city,
            passport_number=self.cleaned_data["passport_number"],
        )
        GuestAccount.objects.create(user=user, guest=guest)
        return user


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ("arrival", "departure")
        widgets = {
            field: forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
            for field in fields
        }

    def clean(self):
        data = super().clean()
        arrival, departure = data.get("arrival"), data.get("departure")
        if not arrival or not departure:
            return data
        today = timezone.localdate()
        if arrival < today or departure <= arrival:
            raise forms.ValidationError("Укажите заезд с сегодняшнего дня и выезд после заезда.")

        room = Room.objects.select_for_update().get(pk=self.instance.listing.room_id)
        if not room.room_type.rates.filter(starts_on__lte=arrival).exists():
            raise forms.ValidationError("На дату заезда ещё нет тарифа.")
        bookings = Reservation.objects.filter(
            listing=self.instance.listing, arrival__lt=departure, departure__gt=arrival,
            stay__check_out__isnull=True,
        ).exclude(pk=self.instance.pk)
        stays = room.stays.all()
        if arrival > today:
            # Будущие даты открытого проживания ограничены плановой бронью.
            stays = stays.filter(check_out__isnull=False)
        if bookings.exists() or overlapping_stays(stays, arrival, departure).exists():
            raise forms.ValidationError("Номер занят в выбранные даты.")
        return data


class ReviewForm(forms.ModelForm):
    rating = forms.IntegerField(label="Оценка", min_value=1, max_value=10)

    class Meta:
        model = Review
        fields = ("rating", "text")
        widgets = {"text": forms.Textarea(attrs={"rows": 5})}
