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
        return self.slots.filter(status="AVAILABLE").count()

    @property
    def occupied_slots(self):
        return self.slots.filter(status="OCCUPIED").count()

    @property
    def reserved_slots(self):
        return self.slots.filter(status="RESERVED").count()

    @property
    def out_of_service_slots(self):
        return self.slots.filter(status="OUT_OF_SERVICE").count()

    @property
    def total_slots(self):
        return self.slots.count()

class ParkingSlot(models.Model):

    SLOT_TYPE_CHOICES = (
        ("STANDARD",    "Standard"),
        ("COMPACT",     "Compact"),
        ("EV_CHARGING", "Electric Vehicle Charging"),
        ("DISABLED",    "Disabled"),
    )

    STATUS_CHOICES = (
        ("AVAILABLE",      "Available"),
        ("OCCUPIED",       "Occupied"),
        ("RESERVED",       "Reserved"),
        ("OUT_OF_SERVICE", "Out of Service"),
    )

    lot = models.ForeignKey(ParkingLot, on_delete=models.CASCADE, related_name="slots")
    slot_number = models.CharField(max_length=20)
    slot_type = models.CharField(max_length=20, choices=SLOT_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    floor = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together     = ("lot", "slot_number")
        ordering            = ["lot", "slot_number"]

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
        return self.status == "AVAILABLE"

    @property
    def is_occupied(self):
        return self.status == "OCCUPIED"

    @property
    def is_reserved(self):
        return self.status == "RESERVED"

    @property
    def is_out_of_service(self):
        return self.status == "OUT_OF_SERVICE"


class SlotPricing(models.Model):

    DURATION_CHOICES = (
        ("HOURLY", "Hourly"),
        ("DAILY",  "Daily Max"),
    )

    lot = models.ForeignKey(
        ParkingLot,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="pricings",
    )

    slot_type = models.CharField(max_length=20, choices=ParkingSlot.SLOT_TYPE_CHOICES)
    duration_unit = models.CharField(max_length=10, choices=DURATION_CHOICES)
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