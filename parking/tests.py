from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User, Permission
from django.contrib.auth.models import Permission
from django.contrib.auth import get_user_model
from faker import Faker
 
from parking.models import ParkingLot, ParkingSlot
from parking.forms import ParkingLotForm, ParkingSlotForm
from model_bakery import baker
 
User = get_user_model() 
fake = Faker()

class ParkingLotFormTest(TestCase):
    def test_lot_form_valid_data(self):
        form = ParkingLotForm(data={
            "name": "Lot A",
            "address": "123, chennai, 642207",
            "capacity": 30,
        })
        self.assertTrue(form.is_valid())

    def test_lot_form_with_no_name_is_invalid_data(self):
        form = ParkingLotForm(data={
            "name": "",
            "address": "123, chennai, 642207",
            "capacity": 30,
        })
        self.assertFalse(form.is_valid())
    
    def test_lot_form_duplicate_name_is_invalid(self):
        form1= ParkingLotForm(data={
            "name": "lot a",          
            "address": "123, chennai, 642207",
            "capacity": 20,
        })
        self.assertTrue(form1.is_valid())
        form1.save()
        form2 = ParkingLotForm(data={
            "name": "lot A",       
            "address": "123, chennai, 642207",
            "capacity": 20,
        })
        self.assertFalse(form2.is_valid())

class ParkingSlotFormTest(TestCase):

    def setUp(self):
        self.lot = ParkingLot.objects.create(
            name="Lot B", address="123, chennai, 642207", capacity=50
        )

    def test_slot_form_valid_data(self):
        form = ParkingSlotForm(data={
            "lot": self.lot.pk,
            "slot_number": "B202",
            "slot_type": "Standard",
            "status": "Available",
        })
        self.assertTrue(form.is_valid())
    
    def test_slot_form_duplicate_slot_in_same_lot_is_invalid(self):
        form1 = ParkingSlotForm(data={
            "lot": self.lot.pk,
            "slot_number": "B202",
            "slot_type": "Standard",
            "status": "Available",
        })
        self.assertTrue(form1.is_valid())
        form1.save()
        form2 = ParkingSlotForm(data={
            "lot": self.lot.pk,
            "slot_number": "B202",
            "slot_type": "Standard",
            "status": "Available",
        })
        self.assertFalse(form2.is_valid())
        self.assertIn("slot_number", form2.errors)
    
class LotCreateViewTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.url = reverse("lot_create")

        self.user = baker.make(User)
        self.user.set_password("Strong@123")
        self.user.save()

        self.user.user_permissions.set(
            Permission.objects.filter(codename="add_parkinglot")
        )
    def test_create_lot_returns_success(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {
            "name": "Lot A",
            "address": fake.address(),
            "capacity": 100,
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(ParkingLot.objects.filter(name="Lot A").exists())
    
    def test_create_lot_without_permission_is_forbidden(self):
        user = User.objects.create_user(
            email= fake.email(),
            full_name= fake.name(),
            password= fake.password()
        )
        self.client.force_login(user)
        response = self.client.post(self.url, {
            "name": "Lot A",
            "address": "Coimbatore",
            "capacity": 10,
        })
        self.assertFalse(ParkingLot.objects.filter(name="Lot A").exists())
        self.assertEqual(response.status_code, 403)

class LotUpdateAndDeleteViewTest(TestCase):
 
    def setUp(self):
        self.client = Client()
 
        self.user = baker.make(User)

        self.user.set_password("Strong@123")
        self.user.save()

        self.user.user_permissions.set(
            Permission.objects.filter(codename__in=["change_parkinglot", "delete_parkinglot"])
        )
        self.lot = baker.make(ParkingLot)

    def test_update_lot_saves_new_values(self):
        self.client.force_login(self.user)
        url = reverse("lot_update", args=[self.lot.pk])
        response = self.client.post(url, {
            "name": "New Name",
            "address": "New Address",
            "capacity": 75,
        })
        self.assertEqual(response.status_code, 200)
        self.lot.refresh_from_db()
        self.assertEqual(self.lot.name, "New Name")

    #Delete
    def test_delete_lot_succeeds(self):
        lot = ParkingLot.objects.create(
            name="Lot B", address="123, chennai, 642207", capacity=50
        )
        self.client.force_login(self.user)
        url = reverse("lot_delete", args=[lot.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
    
    def test_delete_lot_with_occupied_slot_is_blocked(self):
        lot = ParkingLot.objects.create(
            name="Lot B", address="123, chennai, 642207", capacity=50
        )
        slot = ParkingSlot.objects.create(
            lot = lot,
            slot_number = "B202",
            slot_type = "Standard",
            status = "Reserved",
        )
        self.client.force_login(self.user)
        url = reverse("lot_delete", args=[lot.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 400)
    
class SlotViewTest(TestCase):
 
    def setUp(self):
        self.client = Client()
 
        self.user = baker.make(User)
        self.user.set_password("Strong@123")
        self.user.save()

        self.user.user_permissions.set(
            Permission.objects.filter(codename="change_parkingslot")
        )

        self.lot = ParkingLot.objects.create(
            name="Lot B", address="123, chennai, 642207", capacity=50
        )
        self.slot = baker.make(
            ParkingSlot,
            status="Available"
        )

    def test_update_slot_status_succeeds(self):
        self.client.force_login(self.user)
        url = reverse("slot_update", args=[self.slot.pk])
        response = self.client.post(url, {
            "lot": self.lot.pk,
            "slot_number": "F606",
            "slot_type": "Standard",
            "status": "Out of Service",
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        
    def test_delete_slot_without_permission_is_forbidden(self):
        slot = self.slot
        user = User.objects.create_user(
            email= fake.email(),
            full_name= fake.name(),
            password= fake.password(),
        )
        self.client.force_login(user)
        url = reverse("slot_delete", args=[slot.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 403)
        self.assertTrue(ParkingSlot.objects.filter(pk=slot.pk).exists())