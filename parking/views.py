from ajax_datatable.views import AjaxDatatableView
from django.views.generic import CreateView, UpdateView, DeleteView, DetailView, TemplateView
from django.http import JsonResponse
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from .models import ParkingLot
from .forms import ParkingLotForm

class ParkingLotAjaxDatatableView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    AjaxDatatableView
):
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
        ctx         = super().get_context_data(**kwargs)
        ctx["form"] = ParkingLotForm()   # ← form passed so modal renders correctly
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
        })

class LotUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = ParkingLot
    form_class = ParkingLotForm
    permission_required = "parking.change_parkinglot"

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()          # ← required by UpdateView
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
        lot.delete()

        return JsonResponse({
            "success": True,
            "message": "Parking lot deleted successfully"
        })