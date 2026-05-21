from django import forms
from .models import Reservation
from django.utils import timezone

class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ["lot", "start_time", "end_time"]

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start_time")
        end = cleaned_data.get("end_time")
        now = timezone.now()
        if start and start < now:
            self.add_error("start_time", "Start time cannot be in time past")
        if start and end and end <= start:
            self.add_error("end_time", "End time should be greater than start time")
        return cleaned_data

