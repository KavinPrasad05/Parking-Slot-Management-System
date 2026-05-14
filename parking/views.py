from ajax_datatable.views import AjaxDatatableView
from django.views.generic import CreateView, UpdateView, DeleteView, DetailView, TemplateView, View
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from .models import ParkingLot, ParkingSlot, SlotPricing, Reservation
from .forms import ParkingLotForm, ParkingSlotForm, SlotPricingForm, ReservationForm
from django.db.models import Q, Count
from django.utils.dateparse import parse_datetime
import random
from django.utils import timezone
from django.shortcuts import get_object_or_404

# Parking Dashboard

class ParkingDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "parking/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        ctx["total_lots"]      = ParkingLot.objects.count()
        ctx["active_lots"]     = ParkingLot.objects.filter(is_active=True).count()
        ctx["total_slots"]     = ParkingSlot.objects.count()
        ctx["available_slots"] = ParkingSlot.objects.filter(status="Available").count()
        ctx["occupied_slots"]  = ParkingSlot.objects.filter(status="Occupied").count()
        ctx["reserved_slots"]  = ParkingSlot.objects.filter(status="Reserved").count()
        ctx["oos_slots"]       = ParkingSlot.objects.filter(status="Out of Service").count()

        ctx["standard_slots"]  = ParkingSlot.objects.filter(slot_type="Standard").count()
        ctx["compact_slots"]   = ParkingSlot.objects.filter(slot_type="Compact").count()
        ctx["ev_slots"]        = ParkingSlot.objects.filter(slot_type="Electric Vehicle Charging").count()
        ctx["disabled_slots"]  = ParkingSlot.objects.filter(slot_type="Disabled").count()

        total = ctx["total_slots"]
        ctx["lots_summary"] = ParkingLot.objects.annotate(
            slot_count      = Count("slots"),
            available_count = Count("slots", filter=Q(slots__status="Available")),
            occupied_count  = Count("slots", filter=Q(slots__status="Occupied")),
            reserved_count  = Count("slots", filter=Q(slots__status="Reserved")),
            oos_count       = Count("slots", filter=Q(slots__status="Out of Service")),
        ).order_by("name")

        return ctx

# PARKING LOT

class ParkingLotAjaxDatatableView(LoginRequiredMixin, PermissionRequiredMixin, AjaxDatatableView):
    model = ParkingLot
    permission_required = 'parking.view_parkinglot'
    title = 'Parking Lots'
    initial_order = [['name', 'asc']]
    length_menu = [[10, 25, 50, -1], [10, 25, 50, 'All']]

    column_defs = [
        {
            'name': 'id',
            'visible': False,
        },
        {
            'name': 'name',
            'title': 'Name',
            'visible': True,
            'className': 'text-center',
        },
        {
            'name': 'address',
            'title': 'Address',
            'visible': True,
            'className': 'text-center',
        },
        {
            'name': 'capacity',
            'title': 'Capacity',
            'visible': True,
            'className': 'text-center',
        },
        {
            'name': 'is_active',
            'title': 'Status',
            'visible': True,
            'className': 'text-center',
        },
        {
            'name': 'actions',
            'title': 'Actions',
            'visible': True,
            'orderable': False,
            'searchable': False,
            'className': 'text-center',
        },
    ]

    def customize_row(self, row, obj):
        user = self.request.user

        view_btn = (
            f'<button class="btn btn-info btn-sm btn-view" '
            f'data-id="{obj.pk}" title="View">'
            f'<i class="bi bi-eye"></i></button> '
        )

        edit_btn = ''
        if user.has_perm('parking.change_parkinglot'):
            edit_btn = (
                f'<button class="btn btn-success btn-sm btn-edit" '
                f'data-id="{obj.pk}" title="Edit">'
                f'<i class="bi bi-pencil-square"></i></button> '
            )

        delete_btn = ''
        if user.has_perm('parking.delete_parkinglot'):
            delete_btn = (
                f'<button class="btn btn-danger btn-sm btn-delete" '
                f'data-id="{obj.pk}" data-name="{obj.name}" title="Delete">'
                f'<i class="bi bi-trash"></i></button>'
            )

        status = (
            '<span class="badge bg-success">Active</span>'
            if obj.is_active else
            '<span class="badge bg-secondary">Inactive</span>'
        )

        row['is_active'] = status
        row['actions'] = view_btn + edit_btn + delete_btn

        return row
    
class LotListView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = "parking/lot_list.html"
    permission_required = "parking.view_parkinglot"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = ParkingLotForm()   
        return ctx

class LotCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = ParkingLot
    form_class = ParkingLotForm
    permission_required = "parking.add_parkinglot"

    def form_valid(self, form):
        obj = form.save(commit=False)
        obj.created_by = self.request.user
        obj.save()

        return JsonResponse({
            "success": True,
            "message": "Parking lot created successfully",
            "id": obj.id
        })

    def form_invalid(self, form):
        return JsonResponse({
            "success": False,
            "errors": form.errors
        }, status=400)

class LotDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = ParkingLot
    permission_required = "parking.view_parkinglot"

    def get(self, request, *args, **kwargs):
        lot = self.get_object()

        return JsonResponse({
            "id": lot.id,
            "name": lot.name,
            "address": lot.address,
            "capacity": lot.capacity,
            "is_active": lot.is_active,
            "total_slots": lot.total_slots,
            "available_slots": lot.available_slots,
            "occupied_slots": lot.occupied_slots,
            "reserved_slots": lot.reserved_slots,
            "out_of_service_slots": lot.out_of_service_slots,
        })

class LotUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = ParkingLot
    form_class = ParkingLotForm
    permission_required = "parking.change_parkinglot"

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()          
        form = self.form_class(request.POST, instance=self.object)

        if form.is_valid():
            obj = form.save()

            return JsonResponse({
                "success": True,
                "message": "Parking lot updated successfully",
                "id": obj.id
            })

        return JsonResponse({
            "success": False,
            "errors": form.errors
        }, status=400)

class LotDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = ParkingLot
    permission_required = "parking.delete_parkinglot"

    def post(self, request, *args, **kwargs):
        lot = self.get_object()
        if lot.slots.filter(status__in=["Occupied", "Reserved"]).exists():
            return JsonResponse({
                "success": False,
                "message": "Cannot delete lot with occupied or reserved slots.",
            }, status=400)
        lot.delete()

        return JsonResponse({
            "success": True,
            "message": "Parking lot deleted successfully"
        })

# PARKING SLOT

class SlotListView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name      = "parking/slot_list.html"
    permission_required = "parking.view_parkingslot"

    def get_context_data(self, **kwargs):
        ctx  = super().get_context_data(**kwargs)
        ctx["form"] = ParkingSlotForm()   
        ctx["lots"] = ParkingLot.objects.filter(is_active=True)
        ctx["slot_types"] = ParkingSlot.slot_type_choices
        ctx["status_choices"] = ParkingSlot.status_choices
        ctx["total_slots"] = ParkingSlot.objects.count()
        ctx["available"] = ParkingSlot.objects.filter(status="Available").count()
        ctx["occupied"] = ParkingSlot.objects.filter(status="Occupied").count()
        ctx["reserved"] = ParkingSlot.objects.filter(status="Reserved").count()
        ctx["oos"] = ParkingSlot.objects.filter(status="Out of Service").count()
        return ctx
    
class SlotAjaxDatatableView(LoginRequiredMixin, PermissionRequiredMixin, AjaxDatatableView):
    model = ParkingSlot
    permission_required = "parking.view_parkingslot"
    title = "Parking Slots"
    initial_order = [["slot_number", "asc"]]
    length_menu = [[10, 25, 50, -1], [10, 25, 50, "All"]]
    column_defs = [
        {
            "name": "id",          
            "visible": False
        },
        {
            "name": "slot_number",
            "title": "Slot No.", 
            "visible": True, 
            "className": "text-center"},
        {
            "name": "lot", 
            "title": "Lot",
            "foreign_field": "lot__name",
            "visible": True, 
            "className": "text-center",
        },
        {
            "name": "slot_type",   
            "title": "Type",   
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "floor",       
            "title": "Floor",  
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
            "name": "actions", "title": "Actions",
            "visible": True, "orderable": False,
            "searchable": False, "className": "text-center",
        },
    ]

    def customize_row(self, row, obj):
        user = self.request.user

        view_btn = (
            f'<button class="btn btn-info btn-sm btn-view-slot me-1" '
            f'data-id="{obj.pk}" title="View">'
            f'<i class="bi bi-eye"></i></button>'
        )
        edit_btn = ""
        if user.has_perm("parking.change_parkingslot"):
            edit_btn = (
                f'<button class="btn btn-success btn-sm btn-edit-slot me-1" '
                f'data-id="{obj.pk}" title="Edit">'
                f'<i class="bi bi-pencil-square"></i></button>'
            )
        delete_btn = ""
        if user.has_perm("parking.delete_parkingslot"):
            delete_btn = (
                f'<button class="btn btn-danger btn-sm btn-delete-slot" '
                f'data-id="{obj.pk}" '
                f'data-name="{obj.slot_number}" title="Delete">'
                f'<i class="bi bi-trash"></i></button>'
            )
        row["actions"] = view_btn + edit_btn + delete_btn
        return row
    
class SlotCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = ParkingSlot
    form_class = ParkingSlotForm
    permission_required = "parking.add_parkingslot"

    def form_valid(self, form):
        obj = form.save()
        return JsonResponse({
            "success": True,
            "message": f"Slot created successfully.",
            "id": obj.id,
        })

    def form_invalid(self, form):
        return JsonResponse({
            "success": False,
            "errors": form.errors,
        }, status=400)
    
class SlotDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = ParkingSlot
    permission_required = "parking.view_parkingslot"

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        return JsonResponse({
            "id": obj.id,
            "slot_id": obj.slot_id,
            "slot_number": obj.slot_number,
            "lot": obj.lot.name,
            "lot_id": obj.lot.id,
            "slot_type": obj.get_slot_type_display(),
            "slot_type_key": obj.slot_type,
            "status": obj.get_status_display(),
            "status_key": obj.status,
            "floor": obj.floor or "—",
        })

class SlotUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = ParkingSlot
    form_class = ParkingSlotForm
    permission_required = "parking.change_parkingslot"

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.form_class(request.POST, instance=self.object)
        if form.is_valid():
            obj = form.save()
            return JsonResponse({
                "success": True,
                "message": f"Slot updated successfully.",
                "id": obj.id,
            })
        return JsonResponse({
            "success": False,
            "errors": form.errors,
        }, status=400)

class SlotDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = ParkingSlot
    permission_required = "parking.delete_parkingslot"

    def post(self, request, *args, **kwargs):
        slot = self.get_object()
        if slot.status in ["Occupied", "Reserved"]:
            return JsonResponse({
                "success": False,
                "message": "Cannot delete slot with occupied or reserved slots.",
            }, status=400)
        slot.delete()

        return JsonResponse({
            "success": True,
            "message": "Parking slot deleted successfully"
        })

# SLOT PRICING

class PricingListView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = "parking/pricing_list.html"
    permission_required = "parking.view_slotpricing"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = SlotPricingForm()
        ctx["lots"] = ParkingLot.objects.all()
        ctx["slot_types"] = ParkingSlot.slot_type_choices
        return ctx

class PricingAjaxDatatableView(LoginRequiredMixin, PermissionRequiredMixin, AjaxDatatableView):
    model = SlotPricing
    permission_required = "parking.view_slotpricing"
    title = "Slot Pricing"
    initial_order = [["slot_type", "asc"]]
    length_menu = [[10, 25, 50, -1], [10, 25, 50, "All"]]
    column_defs = [
        {
            "name": "id",      
            "visible": False
        },
        {
            "name": "lot", "title": "Lot",
            "foreign_field": "lot__name",
            "visible": True, "className": "text-center",
        },
        {
            "name": "slot_type",     
            "title": "Slot Type", 
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "duration_unit", 
            "title": "Duration",  
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "rate",          
            "title": "Rate",  
            "visible": True, 
            "className": "text-center"
        },
        {
            "name": "created_by", "title": "Created By",
            "foreign_field": "created_by__full_name",
            "visible": True, "className": "text-center",
        },
        {
            "name": "actions", "title": "Actions",
            "visible": True, "orderable": False,
            "searchable": False, "className": "text-center",
        },
    ]
    def customize_row(self, row, obj):
        user = self.request.user
        
        row["created_by"] = obj.created_by.full_name if obj.created_by else "—"
        view_btn = (
            f'<button class="btn btn-info btn-sm btn-view-pricing me-1" '
            f'data-id="{obj.pk}" title="View">'
            f'<i class="bi bi-eye"></i></button>'
        )
        edit_btn = ""
        if user.has_perm("parking.change_slotpricing"):
            edit_btn = (
                f'<button class="btn btn-success btn-sm btn-edit-pricing me-1" '
                f'data-id="{obj.pk}" title="Edit">'
                f'<i class="bi bi-pencil-square"></i></button>'
            )
        delete_btn = ""
        if user.has_perm("parking.delete_slotpricing"):
            delete_btn = (
                f'<button class="btn btn-danger btn-sm btn-delete-pricing" '
                f'data-id="{obj.pk}" title="Delete">'
                f'<i class="bi bi-trash"></i></button>'
            )

        row["actions"] = view_btn + edit_btn + delete_btn
        return row

class PricingCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model               = SlotPricing
    form_class          = SlotPricingForm
    permission_required = "parking.add_slotpricing"

    def form_valid(self, form):
        obj = form.save(commit=False)
        obj.created_by = self.request.user
        obj.save()
        return JsonResponse({
            "success": True,
            "message": "Pricing rule created successfully.",
            "id":      obj.id,
        })
    def form_invalid(self, form):
        return JsonResponse({
            "success": False,
            "errors":  form.errors,
        }, status=400)

class PricingDetailView(LoginRequiredMixin, PermissionRequiredMixin, DetailView):
    model = SlotPricing
    permission_required = "parking.view_slotpricing"

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        return JsonResponse({
            "id": obj.id,
            "lot": obj.lot.name if obj.lot else "All Lots",
            "lot_id": obj.lot.id if obj.lot else None,
            "slot_type": obj.slot_type,
            "slot_type_display": obj.get_slot_type_display(),
            "duration_unit": obj.duration_unit,
            "duration_display": obj.get_duration_unit_display(),
            "rate": str(obj.rate),
        })

class PricingUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = SlotPricing
    form_class = SlotPricingForm
    permission_required = "parking.change_slotpricing"

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = self.form_class(request.POST, instance=self.object)
        if form.is_valid():
            obj = form.save()
            return JsonResponse({
                "success": True,
                "message": "Pricing rule updated successfully.",
                "id":      obj.id,
            })
        return JsonResponse({
            "success": False,
            "errors":  form.errors,
        }, status=400)

class PricingDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = SlotPricing
    permission_required = "parking.delete_slotpricing"

    def post(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.delete()
        return JsonResponse({
            "success": True,
            "message": "Pricing rule deleted successfully.",
        })

class PricingLookupView(LoginRequiredMixin, View):

    def get(self, request, *args, **kwargs):
        slot_type = request.GET.get("slot_type")
        lot_id = request.GET.get("lot_id")

        qs = SlotPricing.objects.filter(slot_type=slot_type)

        if lot_id:
            lot_specific = qs.filter(lot_id=lot_id)
            if lot_specific.exists():
                qs = lot_specific
            else:
                qs = qs.filter(lot__isnull=True)
        else:
            qs = qs.filter(lot__isnull=True)

        data = [{
            "id": p.id,
            "duration_unit":  p.duration_unit,
            "duration_label": p.get_duration_unit_display(),
            "rate": str(p.rate),
        } for p in qs]

        return JsonResponse({"pricing": data})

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


def calculate_fee(slot, lot, start_time, end_time):
    pricing = (
        SlotPricing.objects.filter(slot_type=slot.slot_type, lot=lot).first()
        or SlotPricing.objects.filter(slot_type=slot.slot_type, lot__isnull=True).first()
    )
    if not pricing:
        return None
    hours = (end_time - start_time).total_seconds() / 3600
    if pricing.duration_unit == "Hourly":
        return round(pricing.rate * hours, 2)
    days = max(1, round(hours / 24))
    return round(pricing.rate * days, 2)

class ReservationListView(LoginRequiredMixin,PermissionRequiredMixin, TemplateView):
    template_name = "parking/reservation_list.html"
    permission_required = "parking.view_reservation"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = ReservationForm()
        return ctx
    
class ReservationAjaxDatatableView(LoginRequiredMixin,PermissionRequiredMixin, AjaxDatatableView):
    permission_required = "parking.view_reservation"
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
            "name": "actions",      
            "title": "Actions",      
            "visible": True, "orderable": False, 
            "searchable": False, "className": "text-center"
        },
    ]
    def get_initial_queryset(self, request=None):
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

        row["actions"] = cancel_btn or '-'
        return row

class SlotAvailabilityView(LoginRequiredMixin,PermissionRequiredMixin, View):
    permission_required = "parking.view_parkingslot"
    def get(self, request):
        lot_id = request.GET.get("lot_id")
        vehicle_type = request.GET.get("vehicle_type")
        start_time = request.GET.get("start_time")
        end_time = request.GET.get("end_time")
        if timezone.is_naive(start_time):
            start_time = timezone.make_aware(start_time)
        if timezone.is_naive(end_time):
            end_time = timezone.make_aware(end_time)

        # Validate required inputs
        if not all([lot_id, vehicle_type, start_time, end_time]):
            return JsonResponse({"slots": [], "error": "Invalid or missing input."})

        if end_time <= start_time:
            return JsonResponse({"slots": [], "error": "End time must be after start time."})

        try:
            lot = ParkingLot.objects.get(pk=lot_id, is_active=True)
        except ParkingLot.DoesNotExist:
            return JsonResponse({"slots": [], "error": "Lot not found."})

        slots = get_compatible_slots(lot, vehicle_type, start_time, end_time)

        data = []
        for s in slots:
            data.append({
                "id": s.id,
                "slot_number": s.slot_number,
                "slot_type": s.get_slot_type_display(),
                "floor": s.floor or "—",
                "status": s.status,
            })

        return JsonResponse({"slots": data, "count": len(data)})

class ReservationCreateView(LoginRequiredMixin,PermissionRequiredMixin, View):
    permission_required = "parking.add_reservation"
    def post(self, request):
        form = ReservationForm(request.POST)
        if not form.is_valid():
            return JsonResponse({"success": False, "errors": form.errors}, status=400)

        lot = form.cleaned_data["lot"]
        vehicle_type = form.cleaned_data["vehicle_type"]
        start_time = form.cleaned_data["start_time"]
        end_time = form.cleaned_data["end_time"]

        slots = get_compatible_slots(lot, vehicle_type, start_time, end_time)
        if not slots.exists():
            return JsonResponse({
                "success": False,
                "errors":  {"__all__": ["No compatible slots available"]}
            }, status=400)

        slot = slots.first()
        total_fee = calculate_fee(slot, lot, start_time, end_time)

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
            "message": f"Slot reserved successfully.",
            "pin": reservation.pin,
            "slot_number": slot.slot_number,
            "total_fee": str(total_fee) if total_fee else None,
        })

class ReservationCancelView(LoginRequiredMixin,PermissionRequiredMixin, View):
    permission_required = "parking.change_reservation"
    def post(self, request, pk):
        reservation = get_object_or_404(Reservation, pk=pk, driver=request.user)
        reservation.status = "Cancelled"
        reservation.save()

        return JsonResponse({
            "success": True, 
            "message": "Reservation cancelled"
        })
