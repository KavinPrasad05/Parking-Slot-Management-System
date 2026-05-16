from ajax_datatable.views import AjaxDatatableView
from django.views.generic import TemplateView, View
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from parking.models import ParkingLot, ParkingSlot, SlotPricing
from .models import Reservation
from .forms import ReservationForm
import random
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime
from decimal import Decimal

def get_compatible_slots(lot, vehicle_type, start_time, end_time):
    compatible_types = Reservation.VEHICLE_SLOT_MAP.get(vehicle_type, ["Standard"])

    overlapping_ids = Reservation.objects.filter(
        lot=lot,
        status__in=["Confirmed", "Checked In"],
        start_time__lt=end_time,
        end_time__gt=start_time,
    ).values_list("slot_id", flat=True)

    return ParkingSlot.objects.filter(
        lot=lot,
        slot_type__in=compatible_types,
        status="Available",
    ).exclude(id__in=overlapping_ids).order_by("slot_type", "slot_number")

def calculate_fee(slot, start_time, end_time):
    pricing = SlotPricing.objects.filter(slot_type=slot.slot_type).first()
    
    if not pricing:
        return None
    hours = Decimal((end_time - start_time).total_seconds()) / Decimal(3600)
    return round(pricing.rate * hours, 2)

class ReservationListView(LoginRequiredMixin,PermissionRequiredMixin, TemplateView):
    template_name = "reservation/reservation_list.html"
    permission_required = "reservations.view_reservation"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = ReservationForm()
        return ctx
    
class ReservationAjaxDatatableView(LoginRequiredMixin,PermissionRequiredMixin, AjaxDatatableView):
    permission_required = "reservations.view_reservation"
    model = Reservation
    title = "Reservations"
    initial_order = [["start_time", "desc"]]
    length_menu  = [[10, 25, 50, -1], [10, 25, 50, "All"]]

    column_defs = [
        {
            "name": "id",           
            "visible": False
        },
        {
            "name": "slot",         
            "title": "Slot",         
            "foreign_field": "slot__slot_number", 
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "lot",          
            "title": "Lot",          
            "foreign_field": "lot__name",          
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "vehicle_type", 
            "title": "Vehicle",      
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "start_time",   
            "title": "Start",        
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "end_time",     
            "title": "End",          
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "status",       
            "title": "Status",       
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "final_fee",
            "title": "Final Fee",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "actions",      
            "title": "Actions",      
            "visible": True, "orderable": False, 
            "searchable": False, "className": "text-center"
        },
    ]
    def get_initial_queryset(self, request):
        if request.user.groups.filter(name="Driver").exists():
            return Reservation.objects.filter(driver=request.user).select_related("slot", "lot")
        return Reservation.objects.all().select_related("slot", "lot")
    
    def customize_row(self, row, obj):
        cancel_btn = ""
        if obj.status == "Confirmed":
            cancel_btn = (
                f'<button class="btn btn-danger btn-sm btn-cancel-reservation" '
                f'data-id="{obj.pk}">Cancel</button>'
            )

        row["final_fee"] = obj.final_fee
        row["actions"] = cancel_btn or '-'
        return row

class SlotAvailabilityView(LoginRequiredMixin, View):

    def get(self, request):
        lot_id = request.GET.get("lot_id")
        vehicle_type = request.GET.get("vehicle_type")
        start_time = parse_datetime(request.GET.get("start_time"))
        end_time = parse_datetime(request.GET.get("end_time"))
        if timezone.is_naive(start_time):
            start_time = timezone.make_aware(start_time)
        if timezone.is_naive(end_time):
            end_time = timezone.make_aware(end_time)

        # Validate required inputs

        if end_time <= start_time:
            return JsonResponse({"slots": [], "error": "End time must be after start time."})

        try:
            lot = ParkingLot.objects.get(pk=lot_id, is_active=True)
        except ParkingLot.DoesNotExist:
            return JsonResponse({"slots": [], "error": "Lot not found."})

        slots = get_compatible_slots(lot, vehicle_type, start_time, end_time)

        data = []
        for s in slots:
            fees = calculate_fee(s,start_time, end_time)
            data.append({
                "id": s.id,
                "slot_number": s.slot_number,
                "slot_type": s.get_slot_type_display(),
                "floor": s.floor or "—",
                "estimated_fee":fees
            })

        return JsonResponse({"slots": data, "count": len(data)})

class ReservationCreateView(LoginRequiredMixin,PermissionRequiredMixin, View):
    permission_required = "reservations.add_reservation"
    def post(self, request):
        form = ReservationForm(request.POST)
        if not form.is_valid():
            print("FORM ERRORS:", form.errors)
            return JsonResponse({"success": False, "errors": form.errors}, status=400)

        lot = form.cleaned_data["lot"]
        vehicle_type = request.user.vehicle_type
        start_time = form.cleaned_data["start_time"]
        end_time = form.cleaned_data["end_time"]

        slots = get_compatible_slots(lot, vehicle_type, start_time, end_time)
        if not slots.exists():
            return JsonResponse({
                "success": False,
                "errors":  {"__all__": ["No compatible slots available"]}
            }, status=400)

        slot_id = request.POST.get("slot_id")
        slot = slots.filter(id=slot_id).first() if slot_id else slots.first()
        total_fee   = calculate_fee(slot, start_time, end_time)
        reservation = Reservation.objects.create(
            driver = request.user,
            slot = slot,
            lot = lot,
            vehicle_type = vehicle_type,
            start_time = start_time,
            end_time = end_time,
            status = "Confirmed",
            pin = str(random.randint(100000, 999999)),
        )

        return JsonResponse({
            "success": True,
            "message": "Slot reserved successfully.",
            "lot_name": lot.name,
            "pin": reservation.pin,
            "slot_number": slot.slot_number,
            "start_time": start_time.strftime("%d %b %Y, %H:%M"),
            "end_time": end_time.strftime("%d %b %Y, %H:%M"),
            "total_fee": str(total_fee) if total_fee else None,
        })

class ReservationCancelView(LoginRequiredMixin,PermissionRequiredMixin, View):
    permission_required = "reservations.change_reservation"
    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk, driver=request.user)
        reservation.status = "Cancelled"
        reservation.save()

        return JsonResponse({
            "success": True, 
            "message": "Reservation cancelled"
        })

class AvailableSlotsDatatableView(LoginRequiredMixin, PermissionRequiredMixin, AjaxDatatableView):
    permission_required = "reservations.add_reservation"
    model = ParkingSlot
    title = "Available Slots"
    initial_order = [["slot_type", "asc"]]
    length_menu = [[10, 25, 50], [10, 25, 50]]

    column_defs = [
        {"name": "id", "visible": False},
        {"name": "slot_number", "title": "Slot No.", "visible": True, "className": "text-center"},
        {"name": "slot_type", "title": "Type", "visible": True, "className": "text-center"},
        {"name": "lot", "title": "Lot", "foreign_field": "lot__name", "visible": True, "className": "text-center"},
        {"name": "est_fee", "title": "Fee/hr", "visible": True, "searchable": False, "orderable": False, "className": "text-center"},
        {"name": "actions", "title": "Actions", "visible": True, "orderable": False, "searchable": False, "className": "text-center"},
    ]

    def get_initial_queryset(self, request=None):
        vehicle_type = self.request.user.vehicle_type
        compatible_types = Reservation.VEHICLE_SLOT_MAP.get(vehicle_type, ["Standard"])
        return ParkingSlot.objects.filter(
            slot_type__in=compatible_types,
            status="Available",
            lot__is_active=True,
        ).select_related("lot")

    def customize_row(self, row, obj):
        pricing = SlotPricing.objects.filter(
            slot_type=obj.slot_type,
            lot__isnull=True
        ).first()
        row["est_fee"] = f"{pricing.rate}/hr"
        row["actions"] = (
            f'<button class="btn btn-success btn-sm btn-book-slot" '
            f'data-id="{obj.pk}" data-slot="{obj.slot_number}" '
            f'data-type="{obj.get_slot_type_display()}" '
            f'data-lot="{obj.lot.name}" data-lot-id="{obj.lot.pk}">'
            f'Book Slot</button>'
        )
        return row

# checkin/checkout

class CheckInOutView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = "reservation/checkin_checkout.html"
    permission_required = "reservations.change_reservation"


class ConfirmedReservationDatatableView(LoginRequiredMixin, PermissionRequiredMixin, AjaxDatatableView):
    model = Reservation
    permission_required = "reservations.change_reservation"
    title = "Check In"
    initial_order = [["start_time", "asc"]]
    length_menu = [[10, 25, 50], [10, 25, 50]]

    column_defs = [
        {
            "name": "id",
            "visible": False
        },
        {
            "name": "slot",
            "title": "Slot",
            "foreign_field": "slot__slot_number",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "lot",
            "title": "Lot",
            "foreign_field": "lot__name",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "driver",
            "title": "Driver",
            "foreign_field": "driver__full_name",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "license_plate",
            "title": "License Plate",
            "visible": True,
            "className": "text-center",
            "searchable": True,
            "orderable": False,
        },
        {
            "name": "vehicle_type",
            "title": "Vehicle",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "start_time",
            "title": "Booked Start",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "pin",
            "title": "PIN",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "actions",
            "title": "Actions",
            "visible": True,
            "orderable": False,
            "searchable": False,
            "className": "text-center"
        }
    ]

    def get_initial_queryset(self, request=None):
        return Reservation.objects.filter(status="Confirmed").select_related("slot", "lot", "driver")

    def customize_row(self, row, obj):
        row["license_plate"] = obj.driver.license_plate
        row["actions"] = (
            f'<button class="btn btn-success btn-sm btn-checkin" '
            f'data-id="{obj.pk}" data-slot="{obj.slot.slot_number}" '
            f'data-driver="{obj.driver.full_name}">'
            f'<i class="bi bi-box-arrow-in-right"></i> Check In</button>'
        )
        return row


class CheckedInReservationDatatableView(LoginRequiredMixin, PermissionRequiredMixin, AjaxDatatableView):
    model = Reservation
    permission_required = "reservations.change_reservation"
    title = "Check Out"
    initial_order = [["actual_checkin_time", "asc"]]
    length_menu = [[10, 25, 50], [10, 25, 50]]

    column_defs = [
        {
            "name": "id", 
            "visible": False
        },
        {
            "name": "slot",
            "title": "Slot",
            "foreign_field": "slot__slot_number",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "lot",
            "title": "Lot",
            "foreign_field": "lot__name",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "driver",
            "title": "Driver",
            "foreign_field": "driver__full_name",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "license_plate",
            "title": "License Plate",
            "visible": True,
            "className": "text-center",
            "searchable": True,
            "orderable": False,
        },
        {
            "name": "vehicle_type",
            "title": "Vehicle",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "actual_checkin_time",
            "title": "Checked In At",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "end_time",
            "title": "Expected Out",
            "visible": True,
            "className": "text-center"
        },
        {
            "name": "actions",
            "title": "Actions",
            "visible": True,
            "orderable": False,
            "searchable": False,
            "className": "text-center"
        }
    ]
    def get_initial_queryset(self, request=None):
        return Reservation.objects.filter(status="Checked In").select_related("slot", "lot", "driver")

    def customize_row(self, row, obj):
        row["license_plate"] = obj.driver.license_plate or '-'     
        row["actions"]  = (
            f'<button class="btn btn-primary btn-sm btn-checkout" '
            f'data-id="{obj.pk}" data-slot="{obj.slot.slot_number}" '
            f'data-driver="{obj.driver.full_name}">'
            f'<i class="bi bi-box-arrow-right"></i> Check Out</button>'
        )
        return row


class CheckInView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "reservations.change_reservation"

    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk)
        if reservation.status != "Confirmed":
            return JsonResponse(
                {"success": False, "message": "Reservation is not in Confirmed status."}, status=400
            )
        reservation.status = "Checked In"
        reservation.actual_checkin_time = timezone.now()
        reservation.slot.status = "Occupied"
        reservation.slot.save()
        reservation.save()
        return JsonResponse({
            "success": True,
            "message": f"Checked in: Slot {reservation.slot.slot_number}",
            "checkin_time": reservation.actual_checkin_time.strftime("%d %b %Y, %H:%M"),
        })


class CheckOutView(LoginRequiredMixin, PermissionRequiredMixin, View):
    permission_required = "reservations.change_reservation"

    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk)
        if reservation.status != "Checked In":
            return JsonResponse(
                {"success": False, "message": "Reservation is not in Checked In status."}, status=400
            )

        checkout_time = timezone.now()
        checkin_time = reservation.actual_checkin_time
        final_fee  = calculate_fee(reservation.slot, checkin_time, checkout_time)

        reservation.actual_checkout_time = checkout_time
        reservation.final_fee = final_fee
        reservation.status = "Checked Out"
        reservation.slot.status = "Available"
        reservation.slot.save()
        reservation.save()

        hours = (checkout_time - checkin_time).total_seconds() / 3600

        return JsonResponse({
            "success":   True,
            "message":   f"Checked out: Slot {reservation.slot.slot_number}",
            "final_fee": f"₹{final_fee}" if final_fee is not None else "₹0.00",
            "duration":  f"{hours:.1f} hrs",
        })
