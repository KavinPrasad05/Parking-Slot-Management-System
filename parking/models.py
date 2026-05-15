from django.db import models
from accounts.models import CustomUser
from django.core.validators import MinValueValidator

class ParkingLot(models.Model):

    name = models.CharField(max_length=100,unique=True)
    address = models.TextField()
    capacity = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)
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

    @property
    def available_slots(self):
        return self.slots.filter(status="Available").count()

    @property
    def occupied_slots(self):
        return self.slots.filter(status="Occupied").count()

    @property
    def reserved_slots(self):
        return self.slots.filter(status="Reserved").count()

    @property
    def out_of_service_slots(self):
        return self.slots.filter(status="Out of Service").count()

    @property
    def total_slots(self):
        return self.slots.count()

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
    floor = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("lot", "slot_number")
        ordering = ["lot", "slot_number"]

    def __str__(self):
        return f"{self.lot.name} — {self.slot_number} ({self.get_slot_type_display()})"

    @property
    def slot_id(self):
        """
        Composite display ID.
        e.g. LOTA-A101, BASE-B205
        """
        return f"{self.lot.name[:4].upper()}-{self.slot_number}"

    @property
    def is_available(self):
        return self.status == "Available"

    @property
    def is_occupied(self):
        return self.status == "Occupied"

    @property
    def is_reserved(self):
        return self.status == "Reserved"

    @property
    def is_out_of_service(self):
        return self.status == "Out of Service"


class SlotPricing(models.Model):

    duration_choices = (
        ("Hourly", "Hourly"),
        ("Daily",  "Daily"),
    )

    lot = models.ForeignKey(
        ParkingLot,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="pricings",
    )

    slot_type = models.CharField(max_length=50, choices=ParkingSlot.slot_type_choices)
    duration_unit = models.CharField(max_length=10, choices=duration_choices)
    rate = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    created_by = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        lot_label = self.lot.name if self.lot else "All Lots"
        return (
            f"{lot_label} | "
            f"{self.get_slot_type_display()} | "
            f"{self.get_duration_unit_display()} — "
            f"{self.rate}"
        )

