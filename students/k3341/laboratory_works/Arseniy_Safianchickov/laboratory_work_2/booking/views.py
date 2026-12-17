from datetime import timedelta

from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import OuterRef, Q, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from hotel.models import RoomRate, Stay
from hotel.queries import overlapping_stays

from .forms import ReservationForm, ReviewForm, SignUpForm
from .models import GuestAccount, Hotel, Listing, Reservation, Review


def catalog(request):
    today = timezone.localdate()
    current_rates = RoomRate.objects.filter(
        room_type=OuterRef("room__room_type_id"), starts_on__lte=today,
    ).order_by("-starts_on")
    listings = Listing.objects.select_related("hotel", "room__room_type").annotate(
        rate=Subquery(current_rates.values("daily_rate")[:1]),
    ).order_by("hotel__name", "room__number", "pk")
    q = request.GET.get("q", "").strip()
    capacity = request.GET.get("capacity", "")
    if q:
        listings = listings.filter(
            Q(hotel__name__icontains=q) | Q(hotel__address__icontains=q) |
            Q(room__number__icontains=q) | Q(amenities__icontains=q),
        )
    if capacity in {"1", "2", "3"}:
        listings = listings.filter(room__room_type__capacity__gte=int(capacity))
    return render(request, "catalog.jinja", {
        "page": Paginator(listings, 6).get_page(request.GET.get("page")),
        "q": q, "capacity": capacity,
    })


def room_detail(request, pk):
    listing = get_object_or_404(Listing.objects.select_related("hotel", "room__room_type"), pk=pk)
    rates = listing.room.room_type.rates
    rate = rates.filter(starts_on__lte=timezone.localdate()).order_by("-starts_on").first()
    reviews = Review.objects.filter(reservation__listing=listing).select_related(
        "reservation__stay__guest",
    ).order_by("-pk")
    return render(request, "room.jinja", {"listing": listing, "rate": rate, "reviews": reviews})


@require_http_methods(["GET", "POST"])
def signup(request):
    form = SignUpForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            user = form.save()
        except IntegrityError:
            form.add_error(None, "Логин или номер паспорта уже занят.")
        else:
            login(request, user)
            return redirect("catalog")
    return render(request, "form.jinja", {"form": form, "title": "Регистрация", "submit": "Создать аккаунт"})


@login_required
def reservations(request):
    if not hasattr(request.user, "guestaccount"):
        return redirect("guests")
    items = Reservation.objects.filter(account__user=request.user).select_related(
        "listing__hotel", "listing__room", "stay", "review",
    )
    return render(request, "reservations.jinja", {"items": items})


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def reservation_form(request, listing_id=None, pk=None):
    account = get_object_or_404(GuestAccount, user=request.user)
    if pk is None:
        listing = get_object_or_404(Listing.objects.select_related("hotel", "room"), pk=listing_id)
        item = Reservation(account=account, listing=listing)
    else:
        item = get_object_or_404(
            Reservation.objects.select_for_update(of=("self",)), account=account, pk=pk, stay__isnull=True,
        )
    form = ReservationForm(request.POST if request.method == "POST" else None, instance=item)
    if form.is_valid():
        form.save()
        return redirect("reservations")
    return render(request, "form.jinja", {
        "form": form, "title": "Бронирование", "subtitle": str(item.listing), "submit": "Сохранить",
    })


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def cancel_reservation(request, pk):
    item = get_object_or_404(
        Reservation.objects.select_for_update(of=("self",)), account__user=request.user, pk=pk, stay__isnull=True,
    )
    if request.method == "POST":
        item.delete()
        return redirect("reservations")
    return render(request, "form.jinja", {
        "title": "Удалить бронирование?", "subtitle": str(item.listing),
        "submit": "Удалить", "cancel_url": "reservations",
    })


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def write_review(request, pk):
    item = get_object_or_404(
        Reservation.objects.select_for_update(of=("self",)), account__user=request.user,
        pk=pk, stay__check_out__isnull=False,
    )
    if Review.objects.filter(reservation=item).exists():
        return redirect("room", pk=item.listing_id)
    form = ReviewForm(request.POST if request.method == "POST" else None, instance=Review(reservation=item))
    if form.is_valid():
        form.save()
        return redirect("room", pk=item.listing_id)
    return render(request, "form.jinja", {
        "form": form, "title": "Отзыв о номере", "subtitle": str(item.listing), "submit": "Опубликовать",
    })


@login_required
def guests(request):
    today = timezone.localdate()
    start = today - timedelta(days=29)
    hotel_id = request.GET.get("hotel", "")
    hotels = Hotel.objects.order_by("name")
    stays = overlapping_stays(Stay.objects.filter(room__listing__isnull=False), start, today + timedelta(days=1))
    if hotel_id.isascii() and hotel_id.isdigit() and len(hotel_id) < 19:
        stays = stays.filter(room__listing__hotel_id=int(hotel_id))
    page = Paginator(stays.select_related("guest", "room__listing__hotel").order_by("-check_in", "-pk"), 15)
    return render(request, "guests.jinja", {
        "page": page.get_page(request.GET.get("page")), "hotels": hotels,
        "hotel_id": hotel_id, "start": start, "today": today, "quarter": (today.month - 1) // 3 + 1,
    })
