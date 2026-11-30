from functools import wraps

from django.db import connection, transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import APIException
from rest_framework.response import Response

from . import models, queries, serializers


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT


def hotel_transaction(method):
    @wraps(method)
    @transaction.atomic
    def run(*args, **kwargs):
        # Проверки вместимости, тарифов и графика должны видеть завершённую предыдущую запись.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [0x484F54454C])
        return method(*args, **kwargs)

    return run


def validated(serializer_class, data):
    serializer = serializer_class(data=data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class HotelViewSet(viewsets.ModelViewSet):
    @hotel_transaction
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @hotel_transaction
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @hotel_transaction
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_destroy(self, instance):
        try:
            super().perform_destroy(instance)
        except ProtectedError as error:
            raise Conflict("На эту запись ссылаются другие данные.") from error


class FloorViewSet(HotelViewSet):
    queryset = models.Floor.objects.all()
    serializer_class = serializers.FloorSerializer

    def get_serializer_class(self):
        if self.action == "retrieve":
            return serializers.FloorDetailSerializer
        return super().get_serializer_class()


class RoomTypeViewSet(HotelViewSet):
    queryset = models.RoomType.objects.all()
    serializer_class = serializers.RoomTypeSerializer


class RoomRateViewSet(HotelViewSet):
    queryset = models.RoomRate.objects.select_related("room_type")
    serializer_class = serializers.RoomRateSerializer

    def perform_destroy(self, instance):
        serializers.ensure_unused_rate(instance.room_type, instance.starts_on)
        super().perform_destroy(instance)


class RoomViewSet(HotelViewSet):
    queryset = models.Room.objects.select_related("floor", "room_type")
    serializer_class = serializers.RoomSerializer

    def get_serializer_class(self):
        if self.action == "retrieve":
            return serializers.RoomDetailSerializer
        return super().get_serializer_class()

    @action(detail=True, methods=["get"], url_path="guests")
    def guests(self, request, pk=None):
        room = self.get_object()
        params = validated(serializers.PeriodSerializer, request.query_params)
        guests = queries.in_room(room, params["date_from"], params["date_to"] + queries.DAY)
        return Response(serializers.GuestSummarySerializer(guests, many=True).data)


class CityViewSet(HotelViewSet):
    queryset = models.City.objects.all()
    serializer_class = serializers.CitySerializer


class GuestViewSet(HotelViewSet):
    queryset = models.Guest.objects.all()
    serializer_class = serializers.GuestSerializer


class StayViewSet(HotelViewSet):
    queryset = models.Stay.objects.all()
    serializer_class = serializers.StaySerializer


class EmployeeViewSet(HotelViewSet):
    queryset = models.Employee.objects.all()
    serializer_class = serializers.EmployeeSerializer


class CleaningAssignmentViewSet(HotelViewSet):
    queryset = models.CleaningAssignment.objects.select_related("employee", "floor")
    serializer_class = serializers.CleaningAssignmentSerializer

    @action(detail=True, methods=["post"])
    @hotel_transaction
    def reschedule(self, request, pk=None):
        assignment = self.get_object()
        params = validated(serializers.RescheduleSerializer, request.data)
        old_end = assignment.ends_on
        close = self.get_serializer(
            assignment, data={"ends_on": params["starts_on"]}, partial=True
        )
        close.is_valid(raise_exception=True)
        close.save()

        replacement = self.get_serializer(data={
            "employee": assignment.employee_id,
            "floor": params["floor"].pk,
            "weekday": params["weekday"],
            "starts_on": params["starts_on"],
            "ends_on": old_end,
        })
        replacement.is_valid(raise_exception=True)
        replacement.save()
        return Response(replacement.data, status=status.HTTP_201_CREATED)


class RoomCleaningViewSet(HotelViewSet):
    queryset = models.RoomCleaning.objects.all()
    serializer_class = serializers.RoomCleaningSerializer


class ReportViewSet(viewsets.ViewSet):
    @action(detail=False, methods=["get"])
    def arrivals(self, request):
        city = validated(serializers.ArrivalParams, request.query_params)["city"]
        count = city.arrivals.values("guest_id").distinct().order_by().count()
        return Response({"city": serializers.CitySerializer(city).data, "guest_count": count})

    @action(detail=False, methods=["get"])
    def cleaners(self, request):
        params = validated(serializers.CleaningParams, request.query_params)
        cleanings = queries.guest_cleanings(params["guest"], params["weekday"])
        if "date_from" in params:
            cleanings = cleanings.filter(cleaned_on__range=(params["date_from"], params["date_to"]))
        return Response(serializers.CleaningResultSerializer(cleanings, many=True).data)

    @action(detail=False, methods=["get"], url_path="free-rooms")
    def free_rooms(self, request):
        on_date = validated(serializers.FreeRoomParams, request.query_params)["date"]
        rooms = queries.free_rooms(on_date)
        data = serializers.RoomSerializer(rooms, many=True).data
        return Response({"date": on_date, "free_count": len(data), "rooms": data})

    @action(detail=False, methods=["get"], url_path="co-guests")
    def co_guests(self, request):
        params = validated(serializers.CoGuestsParams, request.query_params)
        guests = queries.co_guests(
            params["guest"], params["date_from"], params["date_to"] + queries.DAY
        )
        return Response(serializers.GuestSummarySerializer(guests, many=True).data)

    @action(detail=False, methods=["get"])
    @hotel_transaction
    def quarterly(self, request):
        quarter = validated(serializers.QuarterParams, request.query_params)["quarter"]
        try:
            return Response(queries.quarterly_report(quarter, timezone.localdate()))
        except ValueError as error:
            raise Conflict(str(error)) from error
