from django.db import transaction
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Skill, Warrior
from .serializers import (
    SkillSerializer,
    WarriorDetailSerializer,
    WarriorEditSerializer,
    WarriorProfessionSerializer,
    WarriorSkillsSerializer,
)


class SkillList(APIView):
    def get(self, request):
        return Response(SkillSerializer(Skill.objects.all(), many=True).data)

    def post(self, request):
        serializer = SkillSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class WarriorProfessions(generics.ListAPIView):
    queryset = Warrior.objects.select_related("profession")
    serializer_class = WarriorProfessionSerializer


class WarriorSkills(generics.ListAPIView):
    queryset = Warrior.objects.prefetch_related("skill_entries__skill")
    serializer_class = WarriorSkillsSerializer


class WarriorDetail(generics.RetrieveUpdateDestroyAPIView):
    queryset = Warrior.objects.select_related("profession").prefetch_related("skill_entries__skill")
    serializer_class = WarriorDetailSerializer

    def get_queryset(self):
        if self.request.method in ("PUT", "PATCH"):
            return Warrior.objects.select_for_update()
        return super().get_queryset()

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return WarriorEditSerializer
        return super().get_serializer_class()

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)
