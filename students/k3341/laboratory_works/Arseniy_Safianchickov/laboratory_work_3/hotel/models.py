from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import F, Q


class Floor(models.Model):
    number = models.SmallIntegerField(unique=True)

    class Meta:
        db_table = "floor"
        ordering = ["number"]


class RoomType(models.Model):
    name = models.CharField(max_length=30, unique=True)
    capacity = models.SmallIntegerField(
        unique=True, validators=[MinValueValidator(1), MaxValueValidator(3)]
    )

    class Meta:
        db_table = "room_type"
        ordering = ["capacity"]
        constraints = [
            models.CheckConstraint(
                condition=Q(capacity__range=(1, 3)), name="room_type_capacity_range"
            ),
        ]


class RoomRate(models.Model):
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rates")
    starts_on = models.DateField()
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = "room_rate"
        ordering = ["room_type", "starts_on"]
        constraints = [
            models.UniqueConstraint(
                fields=["room_type", "starts_on"], name="room_rate_unique_start"
            ),
            models.CheckConstraint(condition=Q(daily_rate__gt=0), name="room_rate_positive"),
        ]


class City(models.Model):
    name = models.CharField(max_length=120, unique=True)

    class Meta:
        db_table = "city"
        ordering = ["name"]


class Guest(models.Model):
    passport_number = models.CharField(max_length=32, unique=True)
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True, null=True)
    home_city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="residents")

    class Meta:
        db_table = "guest"
        ordering = ["last_name", "first_name", "id"]


class Room(models.Model):
    number = models.CharField(max_length=12, unique=True)
    floor = models.ForeignKey(Floor, on_delete=models.PROTECT, related_name="rooms")
    room_type = models.ForeignKey(RoomType, on_delete=models.PROTECT, related_name="rooms")
    phone = models.CharField(max_length=32)
    guests = models.ManyToManyField(Guest, through="Stay", related_name="rooms")

    class Meta:
        db_table = "room"
        ordering = ["number"]


class Stay(models.Model):
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="stays")
    guest = models.ForeignKey(Guest, on_delete=models.PROTECT, related_name="stays")
    arrival_city = models.ForeignKey(City, on_delete=models.PROTECT, related_name="arrivals")
    check_in = models.DateField()
    check_out = models.DateField(blank=True, null=True)

    class Meta:
        db_table = "stay"
        ordering = ["-check_in", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(check_out__isnull=True) | Q(check_out__gt=F("check_in")),
                name="stay_dates_in_order",
            ),
        ]
        indexes = [
            models.Index(fields=["room", "check_in"], name="stay_room_check_in_idx"),
            models.Index(fields=["guest", "check_in"], name="stay_guest_check_in_idx"),
        ]


class Employee(models.Model):
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True, null=True)
    hired_on = models.DateField()
    dismissed_on = models.DateField(blank=True, null=True)

    class Meta:
        db_table = "employee"
        ordering = ["last_name", "first_name", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(dismissed_on__isnull=True) | Q(dismissed_on__gt=F("hired_on")),
                name="employee_dates_in_order",
            ),
        ]


class CleaningAssignment(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="assignments")
    floor = models.ForeignKey(Floor, on_delete=models.PROTECT, related_name="assignments")
    weekday = models.SmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(7)])
    starts_on = models.DateField()
    ends_on = models.DateField(blank=True, null=True)

    class Meta:
        db_table = "cleaning_assignment"
        ordering = ["weekday", "starts_on", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(weekday__range=(1, 7)), name="cleaning_assignment_weekday_range"
            ),
            models.CheckConstraint(
                condition=Q(ends_on__isnull=True) | Q(ends_on__gt=F("starts_on")),
                name="cleaning_assignment_dates_in_order",
            ),
        ]
        indexes = [
            models.Index(fields=["employee", "weekday", "starts_on"], name="assignment_schedule_idx"),
        ]


class RoomCleaning(models.Model):
    assignment = models.ForeignKey(
        CleaningAssignment, on_delete=models.PROTECT, related_name="cleanings"
    )
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="cleanings")
    cleaned_on = models.DateField()

    class Meta:
        db_table = "room_cleaning"
        ordering = ["-cleaned_on", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["assignment", "room", "cleaned_on"], name="room_cleaning_unique_entry"
            ),
        ]
