from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


def clean_email(form):
    email = form.cleaned_data["email"]
    users = User.objects.filter(email__iexact=email)
    if form.instance.pk:
        users = users.exclude(pk=form.instance.pk)
    if users.exists():
        raise forms.ValidationError("Этот адрес уже используется.")
    return email


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта")
    display_name = forms.CharField(label="Имя для отображения", max_length=150)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "display_name", "email")

    def clean_email(self):
        return clean_email(self)


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(label="Электронная почта")
    display_name = forms.CharField(label="Имя для отображения", max_length=150)

    class Meta:
        model = User
        fields = ("display_name", "email")

    def clean_email(self):
        return clean_email(self)
