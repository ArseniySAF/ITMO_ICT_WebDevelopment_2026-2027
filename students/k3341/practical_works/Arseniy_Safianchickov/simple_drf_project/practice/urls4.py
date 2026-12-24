from django.urls import path
from rest_framework.generics import CreateAPIView, ListAPIView

from .models import Warrior
from .serializers import WarriorSerializer


urlpatterns = [
    path("warriors/list/", ListAPIView.as_view(
        queryset=Warrior.objects.order_by("-id"), serializer_class=WarriorSerializer,
    )),
    path("warrior/create1", CreateAPIView.as_view(serializer_class=WarriorSerializer)),
]
