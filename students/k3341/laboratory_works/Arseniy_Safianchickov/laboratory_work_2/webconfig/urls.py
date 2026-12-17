from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path
from rest_framework.authentication import SessionAuthentication

from hotel.views import ReportViewSet, StayViewSet

from booking import views


urlpatterns = [
    path("", views.catalog, name="catalog"),
    path("rooms/<int:pk>/", views.room_detail, name="room"),
    path("rooms/<int:listing_id>/reserve/", views.reservation_form, name="reserve"),
    path("reservations/", views.reservations, name="reservations"),
    path("reservations/<int:pk>/edit/", views.reservation_form, name="edit_reservation"),
    path("reservations/<int:pk>/cancel/", views.cancel_reservation, name="cancel_reservation"),
    path("reservations/<int:pk>/review/", views.write_review, name="review"),
    path("guests/", views.guests, name="guests"),
    path("register/", views.signup, name="signup"),
    path("login/", auth.LoginView.as_view(template_name="login.jinja"), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("admin/", admin.site.urls),
    path("api/stays/", StayViewSet.as_view(
        {"get": "list"}, authentication_classes=[SessionAuthentication],
    ), name="stay-list"),
    path("api/reports/quarterly/", ReportViewSet.as_view(
        {"get": "quarterly"}, authentication_classes=[SessionAuthentication],
    ), name="quarterly"),
]
