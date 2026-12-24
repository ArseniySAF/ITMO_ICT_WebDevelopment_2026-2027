from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone
from djoser.serializers import UserSerializer
from rest_framework import serializers

from . import models
from .queries import DAY, overlapping_stays


class ProfileSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        fields = (*UserSerializer.Meta.fields, "is_staff")
        read_only_fields = (*UserSerializer.Meta.read_only_fields, "is_staff")


def input_values(attrs, instance, *fields):
    return tuple(attrs.get(field, getattr(instance, field, None)) for field in fields)


class FloorSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Floor
        fields = ("id", "number")


class RoomTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.RoomType
        fields = ("id", "name", "capacity")

    def validate_capacity(self, value):
        if self.instance and value != self.instance.capacity and self.instance.rooms.exists():
            raise serializers.ValidationError("Тип уже используется в номерном фонде.")
        return value


def ensure_unused_rate(room_type, starts_on):
    next_start = room_type.rates.filter(starts_on__gt=starts_on).order_by(
        "starts_on"
    ).values_list("starts_on", flat=True).first()
    tomorrow = timezone.localdate() + DAY
    end = min(next_start, tomorrow) if next_start else tomorrow
    if starts_on < end and overlapping_stays(
        models.Stay.objects.filter(room__room_type=room_type), starts_on, end
    ).exists():
        raise serializers.ValidationError("Тариф затрагивает существующие проживания.")


class RoomRateSerializer(serializers.ModelSerializer):
    daily_rate = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))

    class Meta:
        model = models.RoomRate
        fields = ("id", "room_type", "starts_on", "daily_rate")

    def validate(self, attrs):
        room_type, starts_on, daily_rate = input_values(
            attrs, self.instance, "room_type", "starts_on", "daily_rate"
        )
        if self.instance:
            old = (self.instance.room_type, self.instance.starts_on, self.instance.daily_rate)
            if (room_type, starts_on, daily_rate) == old:
                return attrs
            ensure_unused_rate(self.instance.room_type, self.instance.starts_on)
        ensure_unused_rate(room_type, starts_on)
        return attrs


class CitySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.City
        fields = ("id", "name")


class GuestSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Guest
        fields = ("id", "passport_number", "last_name", "first_name", "middle_name", "home_city")


class GuestSummarySerializer(serializers.ModelSerializer):
    home_city = CitySerializer(read_only=True)

    class Meta:
        model = models.Guest
        fields = ("id", "last_name", "first_name", "middle_name", "home_city")


class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Room
        fields = ("id", "number", "floor", "room_type", "phone")

    def validate(self, attrs):
        if self.instance:
            floor, room_type = input_values(attrs, self.instance, "floor", "room_type")
            changed = (floor, room_type) != (self.instance.floor, self.instance.room_type)
            if changed and (self.instance.stays.exists() or self.instance.cleanings.exists()):
                raise serializers.ValidationError("У номера уже есть история заселений или уборок.")
        return attrs


class FloorDetailSerializer(FloorSerializer):
    rooms = RoomSerializer(many=True, read_only=True)

    class Meta(FloorSerializer.Meta):
        fields = (*FloorSerializer.Meta.fields, "rooms")


class RoomDetailSerializer(RoomSerializer):
    guests = serializers.SerializerMethodField()

    class Meta(RoomSerializer.Meta):
        fields = (*RoomSerializer.Meta.fields, "guests")

    def get_guests(self, room):
        guests = room.guests.select_related("home_city").distinct()
        return GuestSummarySerializer(guests, many=True).data


class StaySerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Stay
        fields = ("id", "room", "guest", "arrival_city", "check_in", "check_out")

    def validate(self, attrs):
        room, guest, start, end = input_values(
            attrs, self.instance, "room", "guest", "check_in", "check_out"
        )
        today = timezone.localdate()
        if start > today:
            raise serializers.ValidationError({"check_in": "Дата заезда ещё не наступила."})
        if end is not None and not start < end <= today:
            raise serializers.ValidationError({"check_out": "Укажите дату после заезда и не позднее сегодня."})

        stays = overlapping_stays(models.Stay.objects.all(), start, end)
        if self.instance:
            stays = stays.exclude(pk=self.instance.pk)
        if stays.filter(guest=guest).exists():
            raise serializers.ValidationError({"guest": "У гостя уже есть проживание в эти даты."})
        if not room.room_type.rates.filter(starts_on__lte=start).exists():
            raise serializers.ValidationError({"room": "У типа номера нет тарифа на дату заезда."})

        # Проверяем максимум одновременных проживаний по датам заезда и выезда.
        events = defaultdict(int, {start: 1})
        if end is not None:
            events[end] -= 1
        for other_start, other_end in stays.filter(room=room).values_list("check_in", "check_out"):
            events[max(other_start, start)] += 1
            if other_end is not None:
                events[other_end] -= 1
        occupied = 0
        for day in sorted(events):
            occupied += events[day]
            if occupied > room.room_type.capacity:
                raise serializers.ValidationError({"room": "В эти даты в номере нет свободных мест."})
        return attrs


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Employee
        fields = ("id", "last_name", "first_name", "middle_name", "hired_on", "dismissed_on")

    def validate(self, attrs):
        hired, dismissed = input_values(attrs, self.instance, "hired_on", "dismissed_on")
        if hired > timezone.localdate():
            raise serializers.ValidationError({"hired_on": "Дата приёма ещё не наступила."})
        if dismissed is not None and dismissed <= hired:
            raise serializers.ValidationError({"dismissed_on": "Укажите дату после приёма на работу."})
        if self.instance:
            if self.instance.dismissed_on and dismissed != self.instance.dismissed_on:
                raise serializers.ValidationError({"dismissed_on": "Увольнение уже зафиксировано."})
            if self.instance.assignments.filter(starts_on__lt=hired).exists():
                raise serializers.ValidationError({"hired_on": "До этой даты есть назначения на уборку."})
            if dismissed and models.RoomCleaning.objects.filter(
                assignment__employee=self.instance, cleaned_on__gte=dismissed
            ).exists():
                raise serializers.ValidationError({"dismissed_on": "На эту дату или позже есть уборки."})
        return attrs

    def update(self, instance, validated_data):
        dismissed = validated_data.get("dismissed_on")
        if dismissed and not instance.dismissed_on:
            active = instance.assignments.filter(Q(ends_on__isnull=True) | Q(ends_on__gt=dismissed))
            active.filter(starts_on__lt=dismissed).update(ends_on=dismissed)
            active.filter(starts_on__gte=dismissed).delete()
        return super().update(instance, validated_data)


class CleaningAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.CleaningAssignment
        fields = ("id", "employee", "floor", "weekday", "starts_on", "ends_on")

    def validate(self, attrs):
        employee, floor, weekday, start, end = input_values(
            attrs, self.instance, "employee", "floor", "weekday", "starts_on", "ends_on"
        )
        if start < employee.hired_on:
            raise serializers.ValidationError({"starts_on": "Сотрудник ещё не был принят."})
        if end is not None and end <= start:
            raise serializers.ValidationError({"ends_on": "Укажите дату после начала назначения."})
        if employee.dismissed_on and (end is None or end > employee.dismissed_on):
            raise serializers.ValidationError({"ends_on": "Назначение выходит за период работы."})

        others = employee.assignments.filter(weekday=weekday).filter(
            Q(ends_on__isnull=True) | Q(ends_on__gt=start)
        )
        if end is not None:
            others = others.filter(starts_on__lt=end)
        if self.instance:
            others = others.exclude(pk=self.instance.pk)
            old = (self.instance.employee, self.instance.floor, self.instance.weekday, self.instance.starts_on)
            logs = self.instance.cleanings
            if (employee, floor, weekday, start) != old and logs.exists():
                raise serializers.ValidationError("У назначения есть журнал уборок. Закройте его с нужной даты.")
            if end is not None and logs.filter(cleaned_on__gte=end).exists():
                raise serializers.ValidationError({"ends_on": "На эту дату или позже есть уборки."})
        if others.exists():
            raise serializers.ValidationError("На этот день недели у сотрудника уже есть назначение.")
        return attrs


class RescheduleSerializer(serializers.Serializer):
    floor = serializers.PrimaryKeyRelatedField(queryset=models.Floor.objects.all())
    weekday = serializers.IntegerField(min_value=1, max_value=7)
    starts_on = serializers.DateField()


class RoomCleaningSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.RoomCleaning
        fields = ("id", "assignment", "room", "cleaned_on")

    def validate(self, attrs):
        assignment, room, day = input_values(attrs, self.instance, "assignment", "room", "cleaned_on")
        if day > timezone.localdate():
            raise serializers.ValidationError({"cleaned_on": "Дата уборки ещё не наступила."})
        if room.floor_id != assignment.floor_id:
            raise serializers.ValidationError({"room": "Номер на другом этаже."})
        if (
            day.isoweekday() != assignment.weekday
            or day < assignment.starts_on
            or assignment.ends_on and day >= assignment.ends_on
            or day < assignment.employee.hired_on
            or assignment.employee.dismissed_on and day >= assignment.employee.dismissed_on
        ):
            raise serializers.ValidationError({"cleaned_on": "Назначение не действует в этот день."})
        return attrs


class CleaningResultSerializer(serializers.ModelSerializer):
    employee = EmployeeSerializer(source="assignment.employee", read_only=True)
    room_number = serializers.CharField(source="room.number", read_only=True)

    class Meta:
        model = models.RoomCleaning
        fields = ("id", "room", "room_number", "cleaned_on", "employee")


class PeriodSerializer(serializers.Serializer):
    date_from = serializers.DateField()
    date_to = serializers.DateField()

    def validate(self, attrs):
        start, end = attrs.get("date_from"), attrs.get("date_to")
        if (start is None) != (end is None):
            raise serializers.ValidationError("Укажите обе границы периода.")
        if start is not None and (end < start or end == date.max):
            raise serializers.ValidationError({"date_to": "Укажите допустимую дату конца периода."})
        return attrs


class CoGuestsParams(PeriodSerializer):
    guest = serializers.PrimaryKeyRelatedField(queryset=models.Guest.objects.all())


class CleaningParams(CoGuestsParams):
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)
    weekday = serializers.IntegerField(min_value=1, max_value=7)


class ArrivalParams(serializers.Serializer):
    city = serializers.PrimaryKeyRelatedField(queryset=models.City.objects.all())


class FreeRoomParams(serializers.Serializer):
    date = serializers.DateField(default=timezone.localdate)

    def validate_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("Дата ещё не наступила.")
        return value


class QuarterParams(serializers.Serializer):
    quarter = serializers.IntegerField(min_value=1, max_value=4)
