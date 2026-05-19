from django.urls import path
from .views import (
    ReservationListView,
    ReservationAjaxDatatableView,
    ReservationCreateView,
    ReservationCancelView,
    AvailableSlotsDatatableView, 

    CheckInOutView,
    ConfirmedReservationDatatableView,
    CheckedInReservationDatatableView,
    CheckInView,
    CheckOutView,
    CancelCheckInView,
    CheckedOutHistoryDatatableView,
)

urlpatterns = [
    path("reservations/", ReservationListView.as_view(), name="reservation_list"),
    path("reservations/ajax/", ReservationAjaxDatatableView.as_view(), name="reservation_datatable"),
    path("reservations/available-slots/", AvailableSlotsDatatableView.as_view(), name="available_slots_datatable"),
    path("reservations/create/", ReservationCreateView.as_view(), name="reservation_create"),
    path("reservations/<int:pk>/cancel/", ReservationCancelView.as_view(), name="reservation_cancel"),

    path("checkin-checkout/", CheckInOutView.as_view(), name="checkin_checkout"),
    path("checkin-checkout/pending-datatable/", ConfirmedReservationDatatableView.as_view(), name="checkin_datatable"),
    path("reservations/<int:pk>/cancel-checkin/", CancelCheckInView.as_view(), name="cancel_checkin"),
    path("checkin-checkout/parked-datatable/", CheckedInReservationDatatableView.as_view(), name="checkout_datatable"),
    path("<int:pk>/checkin/", CheckInView.as_view(),  name="reservation_checkin"),
    path("<int:pk>/checkout/", CheckOutView.as_view(), name="reservation_checkout"),
    path("ajax/checked-out-history/", CheckedOutHistoryDatatableView.as_view(), name="checked_out_history_datatable"),

]


