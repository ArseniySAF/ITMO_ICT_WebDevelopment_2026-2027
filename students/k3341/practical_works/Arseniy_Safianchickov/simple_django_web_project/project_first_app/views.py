from django.contrib.auth.mixins import UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_http_methods
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .forms import CarForm, OwnerForm
from .models import Car, Owner


def owners(request):
    return render(request, "owners.html", {
        "owners": Owner.objects.filter(is_staff=False).order_by("last_name", "first_name", "pk"),
    })


def owner_detail(request, pk):
    owner = get_object_or_404(Owner.objects.prefetch_related("licenses", "ownerships__car"), pk=pk, is_staff=False)
    return render(request, "owner.html", {"owner": owner})


@require_http_methods(["GET", "POST"])
def owner_create(request):
    form = OwnerForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        owner = form.save()
        return redirect("owner", pk=owner.pk)
    return render(request, "practice_form.html", {"form": form, "title": "Добавить владельца"})


class CarList(ListView):
    model = Car
    ordering = ("brand", "model", "pk")
    template_name = "cars.html"


class CarDetail(DetailView):
    queryset = Car.objects.prefetch_related("ownerships__owner")
    template_name = "car.html"


class StaffWriteMixin(UserPassesTestMixin):
    login_url = reverse_lazy("admin:login")
    success_url = reverse_lazy("cars")

    def test_func(self):
        return self.request.user.is_staff


class CarCreate(StaffWriteMixin, CreateView):
    model = Car
    form_class = CarForm
    template_name = "practice_form.html"
    extra_context = {"title": "Добавить автомобиль"}


class CarUpdate(StaffWriteMixin, UpdateView):
    model = Car
    form_class = CarForm
    template_name = "practice_form.html"
    extra_context = {"title": "Изменить автомобиль"}


class CarDelete(StaffWriteMixin, DeleteView):
    model = Car
    template_name = "car_delete.html"
