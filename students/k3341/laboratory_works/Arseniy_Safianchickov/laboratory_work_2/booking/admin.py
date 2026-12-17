from django.contrib import admin, messages
from django.db import transaction
from django.utils import timezone

from hotel.models import City, Floor, Guest, Room, RoomRate, RoomType
from hotel.serializers import StaySerializer

from .models import Hotel, Listing, Reservation, Review


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("id", "listing", "visitor", "arrival", "departure", "status")
    list_select_related = ("listing__hotel", "listing__room", "account__user", "stay")
    readonly_fields = ("account", "listing", "arrival", "departure", "stay")
    actions = ("check_in", "check_out")

    @admin.display(description="Гость")
    def visitor(self, item):
        return item.account.user.get_full_name()

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Заселить", permissions=["change"])
    def check_in(self, request, queryset):
        self.change_stays(request, queryset, arriving=True)

    @admin.action(description="Выселить", permissions=["change"])
    def check_out(self, request, queryset):
        self.change_stays(request, queryset, arriving=False)

    def change_stays(self, request, queryset, *, arriving):
        today = timezone.localdate()
        for pk in queryset.values_list("pk", flat=True):
            with transaction.atomic():
                item = Reservation.objects.select_for_update().filter(pk=pk).first()
                if item is None:
                    self.message_user(request, f"Бронь №{pk} уже удалена.", messages.WARNING)
                    continue
                room = Room.objects.select_for_update().get(pk=item.listing.room_id)
                guest = Guest.objects.select_for_update().get(pk=item.account.guest_id)
                if arriving:
                    if item.stay_id or not item.arrival <= today < item.departure or room.stays.filter(check_out__isnull=True).exists():
                        self.message_user(request, f"Бронь №{pk}: заселение сейчас недоступно.", messages.WARNING)
                        continue
                    serializer = StaySerializer(data={
                        "room": room.pk, "guest": guest.pk, "arrival_city": guest.home_city_id,
                        "check_in": today.isoformat(),
                    })
                else:
                    if not item.stay_id or item.stay.check_out:
                        self.message_user(request, f"Бронь №{pk}: активного проживания нет.", messages.WARNING)
                        continue
                    serializer = StaySerializer(item.stay, data={"check_out": today.isoformat()}, partial=True)
                if not serializer.is_valid():
                    self.message_user(request, f"Бронь №{pk}: {serializer.errors}", messages.WARNING)
                    continue
                stay = serializer.save()
                if arriving:
                    item.stay = stay
                    item.save(update_fields=["stay"])
                self.message_user(request, f"Бронь №{pk}: {item.status.lower()}.", messages.SUCCESS)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("reservation", "rating", "text")
    readonly_fields = ("reservation", "rating", "text")

    def has_add_permission(self, request):
        return False


admin.site.register([Hotel, Listing, Floor, RoomType, Room, RoomRate, City])
