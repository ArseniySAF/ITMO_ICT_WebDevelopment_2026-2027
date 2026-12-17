from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Car, Owner


class OwnerForm(UserCreationForm):
    passport_number = forms.CharField(label="Номер паспорта", max_length=32)
    address = forms.CharField(label="Домашний адрес", max_length=200)
    nationality = forms.CharField(label="Национальность", max_length=100)

    class Meta(UserCreationForm.Meta):
        model = Owner
        fields = ("username", "first_name", "last_name", "birth_date", "passport_number", "address", "nationality")
        widgets = {"birth_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}


class CarForm(forms.ModelForm):
    class Meta:
        model = Car
        fields = ("plate", "brand", "model", "color")
