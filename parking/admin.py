# parking/admin.py
from django.contrib import admin
from .models import ParkingLot, ParkingSlot, SlotPricing
from reservations.models import Reservation


@admin.register(SlotPricing)
class SlotPricingAdmin(admin.ModelAdmin):
    list_display  = ("slot_type", "lot", "duration_unit", "rate", "created_by", "created_at")
    list_filter   = ("slot_type", "duration_unit", "lot")
    search_fields = ("slot_type", "lot__name")
    ordering      = ("slot_type", "duration_unit")
    readonly_fields = ("created_by", "created_at")

    fieldsets = (
        ("Pricing Rule", {
            "fields": ("lot", "slot_type", "duration_unit", "rate")
        }),
        ("Meta", {
            "fields": ("created_by", "created_at"),
            "classes": ("collapse",),
        }),
    )

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


# Also register the others so admin has full visibility
@admin.register(ParkingLot)
class ParkingLotAdmin(admin.ModelAdmin):
    list_display  = ("name", "address", "capacity", "is_active", "created_at")
    list_filter   = ("is_active",)
    search_fields = ("name", "address")


@admin.register(ParkingSlot)
class ParkingSlotAdmin(admin.ModelAdmin):
    list_display  = ("slot_number", "lot", "slot_type", "status", "floor")
    list_filter   = ("slot_type", "status", "lot")
    search_fields = ("slot_number", "lot__name")


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display  = ("driver", "slot", "lot", "vehicle_type", "status", "start_time", "total_fee")
    list_filter   = ("status", "vehicle_type", "lot")
    search_fields = ("driver__username", "slot__slot_number", "pin")
    readonly_fields = ("pin", "created_at", "actual_checkin_time", "actual_checkout_time")