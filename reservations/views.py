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
            "name": "total_fee",   
            "title": "Total Fees",    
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
            total_fee = total_fee,
        )

        return JsonResponse({
            "success": True,
            "message": "Slot reserved successfully.",
            "lot_name": lot.name,
            "pin": reservation.pin,
            "slot_number": slot.slot_number,
            "start_time":  start_time.strftime("%d %b %Y, %H:%M"),
            "end_time":    end_time.strftime("%d %b %Y, %H:%M"),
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

