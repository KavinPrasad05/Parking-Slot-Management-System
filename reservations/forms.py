from django import forms
from parking.models import ParkingLot
from .models import Reservation
from accounts.models import CustomUser

class ReservationForm(forms.ModelForm):
    lot = forms.ModelChoiceField(
        queryset=ParkingLot.objects.filter(is_active=True),
        empty_label="Select a lot",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    vehicle_type = forms.ChoiceField(
        choices=[("", "Select vehicle type")] + list(CustomUser.VEHICLE_CHOICES),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    start_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
    )
    end_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"],
    )
    class Meta:
        model = Reservation
        fields = ["lot", "start_time", "end_time"]

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_time")
        end = cleaned_data.get("end_time")
        if start and end and end <= start:
            raise forms.ValidationError("End time must be after start time.")
        return cleaned_data

