from django.urls import path

from . import views


urlpatterns = [
    path("api/skills/", views.SkillList.as_view(), name="skill-list"),
    path("api/warriors/professions/", views.WarriorProfessions.as_view(), name="warrior-professions"),
    path("api/warriors/skills/", views.WarriorSkills.as_view(), name="warrior-skills"),
    path("api/warriors/<int:pk>/", views.WarriorDetail.as_view(), name="warrior-detail"),
]
