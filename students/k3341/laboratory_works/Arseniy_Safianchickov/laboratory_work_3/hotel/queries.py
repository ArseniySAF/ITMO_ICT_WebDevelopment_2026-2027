from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Count, DateField, Exists, OuterRef, Q, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import Floor, Guest, Room, RoomCleaning, RoomRate, Stay


DAY = timedelta(days=1)


def overlapping_stays(stays, start, end):
    if end is not None and end <= start:
        return stays.none()
    stays = stays.filter(Q(check_out__isnull=True) | Q(check_out__gt=start))
    return stays if end is None else stays.filter(check_in__lt=end)


def in_room(room, start, end):
    stays = overlapping_stays(room.stays.all(), start, min(end, timezone.localdate() + DAY))
    return Guest.objects.filter(stays__in=stays).distinct().select_related("home_city")


def guest_cleanings(guest, weekday):
    stays = Stay.objects.filter(
        guest=guest, room_id=OuterRef("room_id"), check_in__lte=OuterRef("cleaned_on")
    ).filter(Q(check_out__isnull=True) | Q(check_out__gt=OuterRef("cleaned_on")))
    return RoomCleaning.objects.filter(
        Exists(stays), cleaned_on__iso_week_day=weekday
    ).select_related("assignment__employee", "room")


def free_rooms(on_date):
    occupied = Stay.objects.filter(
        room_id=OuterRef("pk"), check_in__lte=on_date
    ).filter(Q(check_out__isnull=True) | Q(check_out__gt=on_date))
    return Room.objects.filter(~Exists(occupied))


def co_guests(guest, start, end):
    end = min(end, timezone.localdate() + DAY)
    stays = overlapping_stays(Stay.objects.all(), start, end)
    guest_stays = stays.filter(
        guest=guest, check_in__lt=Coalesce(OuterRef("check_out"), Value(end), output_field=DateField())
    ).filter(Q(check_out__isnull=True) | Q(check_out__gt=OuterRef("check_in")))
    matches = stays.exclude(guest=guest).filter(Exists(guest_stays))
    return Guest.objects.filter(stays__in=matches).distinct().select_related("home_city")


def quarterly_report(quarter, today):
    start = date(today.year, (quarter - 1) * 3 + 1, 1)
    end = date(today.year + 1, 1, 1) if quarter == 4 else date(today.year, quarter * 3 + 1, 1)
    report_end = min(end, today + DAY)
    stay_filter = Q(
        stays__check_in__lt=report_end,
        stays__check_out__gt=start,
    ) | Q(stays__check_in__lt=report_end, stays__check_out__isnull=True)
    if report_end <= start:
        stay_filter = Q(stays__pk__in=[])

    rooms = Room.objects.annotate(
        guest_count=Count("stays__guest", distinct=True, filter=stay_filter)
    ).order_by("number")
    floors = Floor.objects.annotate(
        room_count=Count("rooms")
    ).values("id", "number", "room_count").order_by("number")

    revenue = defaultdict(lambda: Decimal("0.00"))
    revenue_end = min(end, today)
    if start < revenue_end:
        occupied = defaultdict(set)
        stays = overlapping_stays(Stay.objects.all(), start, revenue_end)
        for room_id, check_in, check_out in stays.values_list("room_id", "check_in", "check_out"):
            first_night = max(start, check_in)
            last_day = min(revenue_end, check_out or revenue_end)
            occupied[room_id].update(
                first_night + offset * DAY for offset in range((last_day - first_night).days)
            )

        rates = defaultdict(list)
        for rate in RoomRate.objects.filter(starts_on__lt=revenue_end).order_by("-starts_on"):
            rates[rate.room_type_id].append(rate)

        for room in rooms:
            for night in occupied[room.id]:
                rate = next(
                    (rate for rate in rates[room.room_type_id] if rate.starts_on <= night),
                    None,
                )
                if rate is None:
                    raise ValueError(f"Для номера {room.number} нет тарифа на {night}.")
                revenue[room.id] += rate.daily_rate

    return {
        "year": today.year,
        "quarter": quarter,
        "date_from": start,
        "date_to": end - DAY,
        "rooms": [
            {
                "id": room.id,
                "number": room.number,
                "guest_count": room.guest_count,
                "revenue": f"{revenue[room.id]:.2f}",
            }
            for room in rooms
        ],
        "floors": list(floors),
        "total_revenue": f"{sum(revenue.values(), Decimal('0.00')):.2f}",
    }
