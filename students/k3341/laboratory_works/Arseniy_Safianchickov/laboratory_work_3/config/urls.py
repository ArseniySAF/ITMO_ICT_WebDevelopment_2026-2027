from django.urls import include, path
from djoser.views import TokenCreateView, TokenDestroyView, UserViewSet
from rest_framework.routers import DefaultRouter

from hotel import views


router = DefaultRouter()
router.register("floors", views.FloorViewSet)
router.register("room-types", views.RoomTypeViewSet)
router.register("room-rates", views.RoomRateViewSet)
router.register("rooms", views.RoomViewSet)
router.register("cities", views.CityViewSet)
router.register("guests", views.GuestViewSet)
router.register("stays", views.StayViewSet)
router.register("employees", views.EmployeeViewSet)
router.register("cleaning-assignments", views.CleaningAssignmentViewSet)
router.register("room-cleanings", views.RoomCleaningViewSet)
router.register("reports", views.ReportViewSet, basename="reports")

urlpatterns = [
    path("api/", include(router.urls)),
    path(
        "auth/users/",
        UserViewSet.as_view({"post": "create"}, authentication_classes=[]),
        name="user-list",
    ),
    path("auth/users/me/", UserViewSet.as_view({"get": "me", "patch": "me"}), name="user-me"),
    path("auth/users/set_password/", UserViewSet.as_view({"post": "set_password"}), name="set-password"),
    path("auth/token/login/", TokenCreateView.as_view(authentication_classes=[]), name="login"),
    path("auth/token/logout/", TokenDestroyView.as_view(), name="logout"),
]
