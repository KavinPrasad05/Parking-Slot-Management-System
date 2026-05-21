# parking/admin.py
from django.contrib import admin
from .models import SlotPricing

@admin.register(SlotPricing)
class SlotPricingAdmin(admin.ModelAdmin):
    list_display = ("slot_type", "rate")
    search_fields = ("slot_type", "lot__name")

    