from django import forms
from django.contrib.auth.forms import (
UserCreationForm,
AuthenticationForm
)
from .models import CustomUser

class RegisterForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = [ "full_name", "email", "role", "license_plate", "vehicle_type", ]
        widgets = {
            "full_name":forms.TextInput(attrs={
                "class": "form-control", 
                "placeholder": "Enter Full Name"
            }),
            "email": forms.EmailInput(attrs={ 
                "class": "form-control", 
                "placeholder": "Enter Email" 
            }),
            "role": forms.Select(attrs={ 
                "class": "form-select select2" 
            }),
            "license_plate": forms.TextInput(attrs={ 
                "class": "form-control", 
                "placeholder": "Enter License Plate" 
            }),
            "vehicle_type": forms.Select(attrs={ 
                "class": "form-select select2" 
            }),
        }
    password1 = forms.CharField(widget=forms.PasswordInput(attrs={ 
        "class": "form-control", 
        "placeholder": "Enter Password" 
    }))
    password2 = forms.CharField( widget=forms.PasswordInput(attrs={ 
        "class": "form-control", 
        "placeholder": "Confirm Password" 
    }))

    def clean_email(self):
        email = self.cleaned_data.get("email").strip().lower()
        if CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError(
                "Email with this user already exists"
            )

        return email

    def clean(self): 
        cleaned_data = super().clean() 
        role = cleaned_data.get("role") 
        license_plate = cleaned_data.get("license_plate")
        vehicle_type = cleaned_data.get("vehicle_type") 

        if role == "DRIVER":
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




