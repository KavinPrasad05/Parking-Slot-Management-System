from django.urls import path
from .views import (
    ReservationListView,
    ReservationAjaxDatatableView,
    ReservationCreateView,
    ReservationCancelView,
    SlotAvailabilityView,

    CheckInOutView,
    ConfirmedReservationDatatableView,
    CheckedInReservationDatatableView,
    CheckInView,
    CheckOutView,
    ReservationSearchByPlateView,
)

urlpatterns = [
    path("reservations/", ReservationListView.as_view(), name="reservation_list"),
    path("reservations/ajax/", ReservationAjaxDatatableView.as_view(), name="reservation_datatable"),
    path('reservations/availability/', SlotAvailabilityView.as_view(), name='slot_availability'),
    path("reservations/create/", ReservationCreateView.as_view(), name="reservation_create"),
    path("reservations/<int:pk>/cancel/", ReservationCancelView.as_view(), name="reservation_cancel"),
    path("reservations/slots/available/", SlotAvailabilityView.as_view(), name="slot_availability"),
]


