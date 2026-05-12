from django import forms
from django.contrib.auth.forms import (
UserCreationForm,
AuthenticationForm
)
from .models import CustomUser
from django.contrib.auth.models import Group

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group

from .models import CustomUser


class RegisterForm(UserCreationForm):

    role = forms.ModelChoiceField(
        queryset=Group.objects.filter(
            name__in=[
                "Admin",
                "Parking Manager",
                "Driver"
            ]
        ),
        widget=forms.Select(
            attrs={
                "class": "form-select select2"
            }
        )
    )

    password1 = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter Password"
            }
        )
    )

    password2 = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Confirm Password"
            }
        )
    )

    class Meta:

        model = CustomUser

        fields = [
            "full_name",
            "email",
            "role",
            "license_plate",
            "vehicle_type",
        ]

        widgets = {

            "full_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter Full Name"
                }
            ),

            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter Email"
                }
            ),

            "license_plate": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter License Plate"
                }
            ),

            "vehicle_type": forms.Select(
                attrs={
                    "class": "form-select select2"
                }
            ),

        }

    def clean_email(self):

        email = self.cleaned_data.get("email").strip().lower()
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError("Email already exists")
        return email

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")
        license_plate = cleaned_data.get("license_plate")
        vehicle_type = cleaned_data.get("vehicle_type")

        if role and role.name == "Driver":
            if not license_plate:
                self.add_error(
                    "license_plate",
                    "License plate is mandatory for drivers"
                )
            if not vehicle_type:
                self.add_error(
                    "vehicle_type",
                    "Vehicle type is mandatory for drivers"
                )

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.full_name = self.cleaned_data["full_name"]
        user.email = self.cleaned_data["email"]
        user.license_plate = self.cleaned_data["license_plate"]
        user.vehicle_type = self.cleaned_data["vehicle_type"]
        if commit:
            user.save()
            user.groups.add(self.cleaned_data['role'])
        return user
    
class LoginForm(AuthenticationForm):
    username = forms.EmailField(widget=forms.EmailInput(attrs={
         "class": "form-control",
        "placeholder": "Enter Email"
        })
    )
    password = forms.CharField( widget=forms.PasswordInput(attrs={ 
        "class": "form-control", 
        "placeholder": "Enter Password" 
        }) 
    )




