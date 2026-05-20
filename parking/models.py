from django.db import models
from accounts.models import CustomUser
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError

class ParkingLot(models.Model):

    name = models.CharField(max_length=100,unique=True)
    address = models.TextField()
    capacity = models.PositiveIntegerField()
    created_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

class ParkingSlot(models.Model):

    slot_type_choices = (
        ("Standard", "Standard"),
        ("Compact", "Compact"),
        ("Electric Vehicle Charging", "Electric Vehicle Charging"),
        ("Disabled", "Disabled"),
    )

    status_choices = (
        ("Available", "Available"),
        ("Occupied", "Occupied"),
        ("Reserved", "Reserved"),
        ("Out of Service", "Out of Service"),
    )

    lot = models.ForeignKey(ParkingLot, on_delete=models.CASCADE, related_name="slots")
    slot_number = models.CharField(max_length=50)
    slot_type = models.CharField(max_length=50, choices=slot_type_choices)
    status = models.CharField(max_length=50, choices=status_choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("lot", "slot_number")
        ordering = ["lot", "slot_number"]

    def clean(self):
        if self.lot_id:
            existing = ParkingSlot.objects.filter(lot = self.lot)
            if self.pk:
                existing = existing.exclude(pk=self.pk)
            if existing.count() >= self.lot.capacity:
                raise ValidationError(f'"{self.lot.name}" is at full capacity')

class SlotPricing(models.Model):

    slot_type = models.CharField(max_length=50, choices=ParkingSlot.slot_type_choices, unique=True)
    rate = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


