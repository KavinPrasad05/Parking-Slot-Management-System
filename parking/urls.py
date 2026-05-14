from django.urls import path
from .views import (
    ParkingDashboardView,

    LotListView,
    ParkingLotAjaxDatatableView,
    LotCreateView,
    LotDetailView,
    LotUpdateView,
    LotDeleteView,

    SlotListView,
    SlotAjaxDatatableView,
    SlotCreateView,
    SlotDetailView,
    SlotUpdateView,
    SlotDeleteView,

    PricingListView,
    PricingAjaxDatatableView,
    PricingCreateView,
    PricingLookupView,
    PricingDetailView,
    PricingUpdateView,
    PricingDeleteView,

    ReservationListView,
    ReservationAjaxDatatableView,
    ReservationCreateView,
    ReservationCancelView,
    SlotAvailabilityView,
)

urlpatterns = [

    # Dashboard 
    path("", ParkingDashboardView.as_view(), name="dashboard"),

    # Parking Lots 
    path("lot/", LotListView.as_view(), name="lot_list"),
    path("lot/ajax/", ParkingLotAjaxDatatableView.as_view(), name="lot_datatable"),
    path("lot/create/", LotCreateView.as_view(), name="lot_create"),
    path("lot/<int:pk>/", LotDetailView.as_view(), name="lot_get"),
    path("lot/<int:pk>/update/", LotUpdateView.as_view(), name="lot_update"),
    path("lot/<int:pk>/delete/", LotDeleteView.as_view(), name="lot_delete"),

    # Parking Slots
    path("slot/", SlotListView.as_view(), name="slot_list"),
    path("slot/ajax/", SlotAjaxDatatableView.as_view(), name="slot_datatable"),
    path("slot/create/", SlotCreateView.as_view(), name="slot_create"),
    path("slot/<int:pk>/", SlotDetailView.as_view(), name="slot_detail"),
    path("slot/<int:pk>/update/", SlotUpdateView.as_view(), name="slot_update"),
    path("slot/<int:pk>/delete/", SlotDeleteView.as_view(), name="slot_delete"),

    # Pricing 
    path("pricing/", PricingListView.as_view(), name="pricing_list"),
    path("pricing/ajax/", PricingAjaxDatatableView.as_view(), name="pricing_datatable"),
    path("pricing/create/", PricingCreateView.as_view(), name="pricing_create"),
    path("pricing/lookup/", PricingLookupView.as_view(), name="pricing_lookup"),
    path("pricing/<int:pk>/", PricingDetailView.as_view(), name="pricing_detail"),
    path("pricing/<int:pk>/update/", PricingUpdateView.as_view(), name="pricing_update"),
    path("pricing/<int:pk>/delete/", PricingDeleteView.as_view(), name="pricing_delete"),

    #Reservation
    path("reservations/", ReservationListView.as_view(), name="reservation_list"),
    path("reservations/ajax/", ReservationAjaxDatatableView.as_view(), name="reservation_datatable"),
    path("reservations/create/", ReservationCreateView.as_view(), name="reservation_create"),
    path("reservations/<int:pk>/cancel/", ReservationCancelView.as_view(), name="reservation_cancel"),
    path("reservations/slots/available/", SlotAvailabilityView.as_view(), name="slot_availability"),

]