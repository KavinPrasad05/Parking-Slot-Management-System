from django.urls import path
from .views import ParkingLotAjaxDatatableView, LotCreateView, LotDetailView, LotUpdateView, LotDeleteView, LotListView

urlpatterns = [
    path("", LotListView.as_view(), name="lot_list"),
    path("ajax/lots/", ParkingLotAjaxDatatableView.as_view(), name="lot_datatable"),
    path("lot/create/", LotCreateView.as_view(), name="lot_create"),
    path("lot/<int:pk>/", LotDetailView.as_view(), name="lot_get"),
    path("lot/<int:pk>/update/", LotUpdateView.as_view(), name="lot_update"),
    path("lot/<int:pk>/delete/", LotDeleteView.as_view(), name="lot_delete"),
]