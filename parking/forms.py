from django import forms
from .models import ParkingLot, ParkingSlot, SlotPricing, Reservation
from accounts.models import CustomUser

class ParkingLotForm(forms.ModelForm):

    class Meta:
        model  = ParkingLot
        fields = [
            "name",
            "address",
            "capacity",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Lot A, Basement Parking",
            }),
            "address": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Full address of the parking lot",
            }),
            "capacity": forms.NumberInput(attrs={
                "class": "form-control",
            }),
            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }

    def clean_name(self):
        name = self.cleaned_data.get("name", "").strip()
        qs   = ParkingLot.objects.filter(name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(
                "A parking lot with this name already exists."
            )
        return name

class ParkingSlotForm(forms.ModelForm):

    lot = forms.ModelChoiceField(
        queryset=ParkingLot.objects.filter(is_active=True),
        empty_label="Select a lot",       
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )
    slot_type = forms.ChoiceField(
        choices=[("", "Select type")] + list(ParkingSlot.slot_type_choices),
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )
    status = forms.ChoiceField(
        choices=[("", "Select status")] + list(ParkingSlot.status_choices),
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )

    class Meta:
        model  = ParkingSlot
        fields = [
            "lot",
            "slot_number",
            "slot_type",
            "status",
            "floor",
        ]
        widgets = {
            "slot_number": forms.TextInput(attrs={
                "class": "form-control text-uppercase",
                "placeholder": "e.g. A101, B205",
            }),
            "floor": forms.TextInput(attrs={
                "class":       "form-control",
                "placeholder": "e.g. G, 1, B1 (optional)",
            }),
        }

    def clean_slot_number(self):
        return self.cleaned_data.get("slot_number", "").strip().upper()

    def clean(self):
        cleaned_data  = super().clean()
        lot           = cleaned_data.get("lot")
        slot_number   = cleaned_data.get("slot_number")

        if lot and slot_number:
            qs = ParkingSlot.objects.filter(
                lot=lot,
                slot_number=slot_number
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                self.add_error(
                    "slot_number",
                    f"Slot '{slot_number}' already exists in {lot.name}."
                )

        return cleaned_data


class SlotPricingForm(forms.ModelForm):

    lot = forms.ModelChoiceField(
        queryset=ParkingLot.objects.all(),
        required=False,
        empty_label="— All Lots —",
        widget=forms.Select(attrs={
            "class": "form-select select2",
            "id":    "id_pricing_lot",
        })
    )

    class Meta:
        model  = SlotPricing
        fields = [
            "lot",
            "slot_type",
            "duration_unit",
            "rate",
        ]
        widgets = {
            "slot_type": forms.Select(attrs={
                "class": "form-select select2",
                "id":    "id_pricing_slot_type",
            }),
            "duration_unit": forms.Select(attrs={
                "class": "form-select select2",
                "id":    "id_pricing_duration",
            }),
            "rate": forms.NumberInput(attrs={
                "class": "form-control"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        lot = cleaned_data.get("lot")
        slot_type = cleaned_data.get("slot_type")
        duration_unit = cleaned_data.get("duration_unit")

        # Check for duplicate pricing rule
        if slot_type and duration_unit:
            qs = SlotPricing.objects.filter(
                slot_type=slot_type,
                duration_unit=duration_unit,
                lot=lot,
            )
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError(
                    "A pricing rule already exists."
                )

        return cleaned_data
    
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
    )
    end_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"class": "form-control", "type": "datetime-local"}),
    )
    class Meta:
        model = Reservation
        fields = ["lot", "start_time", "end_time"]

