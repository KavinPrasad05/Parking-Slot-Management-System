from ajax_datatable.views import AjaxDatatableView
from django.views.generic import CreateView, UpdateView, DeleteView, DetailView, TemplateView
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from .models import ParkingLot, ParkingSlot
from reservations.models import Reservation
from .forms import ParkingLotForm, ParkingSlotForm
from django.db.models import Q, Count

# Parking Dashboard

class ParkingDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "parking/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["total_lots"] = ParkingLot.objects.count()
        slot_stats = ParkingSlot.objects.aggregate(
            total_slots = Count("id"),
            available_slots = Count("id", filter = Q(status = "Available")),
            occupied_slots = Count("id", filter = Q(status = "Occupied")),
            reserved_slots = Count("id", filter = Q(status = "Reserved")),
            oos_slots = Count("id", filter = Q(status = "Out of Service")),
        )
        ctx.update(slot_stats)
        # ctx["total_slots"] = ParkingSlot.objects.count()
        # ctx["available_slots"] = ParkingSlot.objects.filter(status="Available").count()
        # ctx["occupied_slots"] = ParkingSlot.objects.filter(status="Occupied").count()
        # ctx["reserved_slots"] = ParkingSlot.objects.filter(status="Reserved").count()
        # ctx["oos_slots"] = ParkingSlot.objects.filter(status="Out of Service").count()
        ctx["total_reservations"] = Reservation.objects.count()
        ctx["active_reservations"] = Reservation.objects.filter(status__in=["Confirmed", "Checked In"]).count()
        ctx["lots_summary"] = ParkingLot.objects.annotate(
            slot_count = Count("slots"),
            available_count = Count("slots", filter=Q(slots__status="Available")),
            occupied_count = Count("slots", filter=Q(slots__status="Occupied")),
            reserved_count = Count("slots", filter=Q(slots__status="Reserved")),
            oos_count  = Count("slots", filter=Q(slots__status="Out of Service")),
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
            'name': 'id', 'visible': False,
        },
        {
            'name': 'name','title': 'Name',
            'visible': True,'className': 'text-center',
        },
        {
            'name': 'address','title': 'Address',
            'visible': True,'className': 'text-center',
        },
        {
            'name': 'capacity','title': 'Capacity',
            'visible': True,'className': 'text-center',
        },
        {
            'name': 'actions','title': 'Actions',
            'visible': True,'orderable': False,
            'searchable': False,'className': 'text-center',
        },
    ]

    def customize_row(self, row, obj):
        user = self.request.user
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

        row['actions'] = edit_btn + delete_btn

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
        })

class LotUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = ParkingLot
    form_class = ParkingLotForm
    permission_required = "parking.change_parkinglot"

    def form_valid(self, form):
        obj = form.save()
        return JsonResponse({
            "success": True,
            "message": "Parking lot updated successfully",
            "id": obj.id
        })

    def form_invalid(self, form):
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
    template_name  = "parking/slot_list.html"
    permission_required = "parking.view_parkingslot"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["form"] = ParkingSlotForm()   
        return ctx
    
class SlotAjaxDatatableView(LoginRequiredMixin, PermissionRequiredMixin, AjaxDatatableView):
    model = ParkingSlot
    permission_required = "parking.view_parkingslot"
    title = "Parking Slots"
    initial_order = [["slot_number", "asc"]]
    length_menu = [[10, 25, 50, -1], [10, 25, 50, "All"]]
    column_defs = [
        {
            "name": "id", "visible": False
        },
        {
            "name": "slot_number","title": "Slot No.", 
            "visible": True, "className": "text-center"},
        {
            "name": "lot", "title": "Lot",
            "foreign_field": "lot__name","visible": True, 
            "className": "text-center",
        },
        {
            "name": "slot_type", "title": "Type",   
            "visible": True, "className": "text-center"
        },
        {
            "name": "status", "title": "Status", 
            "visible": True, "className": "text-center"
        },
        {
            "name": "actions", "title": "Actions",
            "visible": True, "orderable": False,
            "searchable": False, "className": "text-center",
        },
    ]

    def customize_row(self, row, obj):
        user = self.request.user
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
        row["actions"] = edit_btn + delete_btn
        return row
    
class SlotCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = ParkingSlot
    form_class = ParkingSlotForm
    permission_required = "parking.add_parkingslot"

    def form_valid(self, form):
        obj = form.save()
        return JsonResponse({
            "success": True,
            "message":"Slot created successfully.",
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
            "slot_number": obj.slot_number,
            "lot": obj.lot.name,
            "lot_id": obj.lot.id,
            "slot_type": obj.slot_type,
            "status": obj.status,
        })

class SlotUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = ParkingSlot
    form_class = ParkingSlotForm
    permission_required = "parking.change_parkingslot"

    def form_valid(self, form):
        obj = form.save()
        return JsonResponse({
            "success": True,
            "message": f"Slot updated successfully.",
            "id": obj.id,
        })
    
    def form_invalid(self, form):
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

