from django.db import models
from accounts.models import CustomUser
from parking.models import ParkingLot, ParkingSlot

# Create your models here.
class Reservation(models.Model):
    STATUS_CHOICES = (
        ("Pending", "Pending"),
        ("Confirmed", "Confirmed"),
        ("Checked In", "Checked In"),
        ("Checked Out", "Checked Out"),
        ("Cancelled", "Cancelled"),
    )
    VEHICLE_SLOT_MAP = {
        "SEDAN": ["Standard", "Compact", "Electric Vehicle Charging"],
        "SUV": ["Standard", "Electric Vehicle Charging"],
        "HATCHBACK": ["Standard", "Compact", "Electric Vehicle Charging"],
        "BIKE": ["Compact"],
        "TRUCK": ["Standard"],
    }

    driver = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reservations')
    slot = models.ForeignKey(ParkingSlot, on_delete=models.CASCADE, related_name="reservations")
    lot = models.ForeignKey(ParkingLot, on_delete=models.CASCADE, related_name="reservations")
    vehicle_type = models.CharField(max_length=50, choices=CustomUser.VEHICLE_CHOICES)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    actual_checkin_time  = models.DateTimeField(null=True, blank=True)
    actual_checkout_time = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    pin = models.CharField(max_length=6, blank=True)
    total_fee = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    final_fee = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.driver.full_name} — {self.slot.slot_number} ({self.status})"
