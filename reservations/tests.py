import random
from decimal import Decimal
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.utils import timezone
from faker import Faker
from django.test import TestCase
from django.utils import timezone
from django.core import mail
from datetime import timedelta
from .tasks import send_expiry_warnings, send_booking_confirmation, send_checkout_receipt
from model_bakery import baker
from parking.models import ParkingLot, ParkingSlot, SlotPricing
from reservations.models import Reservation


User = get_user_model()
fake = Faker()

def make_lot(name="Lot A", address="1 Main St", capacity=50):
    return ParkingLot.objects.create(name=name, address=address, capacity=capacity)

def make_slot(lot, slot_number="A101", slot_type="Standard", status="Available"):
    return ParkingSlot.objects.create(
        lot=lot,
        slot_number=slot_number,
        slot_type=slot_type,
        status=status,
    )

def make_pricing(slot_type="Standard", rate=Decimal("50.00")):
    return SlotPricing.objects.get_or_create(slot_type=slot_type, defaults={"rate": rate})[0]

def make_driver(email=None, vehicle_type="SEDAN"):
    return User.objects.create_user(
        email=email or fake.email(),
        full_name=fake.name(),
        password="testpass123",
        vehicle_type=vehicle_type,
        license_plate=fake.license_plate(),
    )

def make_reservation(driver, slot, lot, status="Confirmed", **kwargs):
    now = timezone.now()
    return Reservation.objects.create(
        driver=driver,
        slot=slot,
        lot=lot,
        vehicle_type=driver.vehicle_type,
        start_time=kwargs.get("start_time", now),
        end_time=kwargs.get("end_time", now + timezone.timedelta(hours=2)),
        status=status,
        pin=str(random.randint(100000, 999999)),
    )

class ReservationCRUDTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.now = timezone.now()

        self.driver = make_driver(email="driver@example.com")
        self.driver.user_permissions.set(
            Permission.objects.filter(
                codename__in=["add_reservation", "change_reservation"]
            )
        )
        self.lot  = make_lot()
        self.slot = make_slot(self.lot, "A101", "Standard", "Available")
        make_pricing("Standard", Decimal("50.00"))

    def test_create_reservation_succeeds(self):
        self.client.force_login(self.driver)
        start = timezone.localtime(timezone.now()) + timezone.timedelta(hours=6)
        end = start + timezone.timedelta(hours=3)
        response = self.client.post(reverse("reservation_create"), {
            "lot": self.lot.pk,
            "slot_id": self.slot.pk,
            "start_time": start.strftime("%Y-%m-%d %H:%M"),
            "end_time": end.strftime("%Y-%m-%d %H:%M"),
        })
        data = response.json()
        print(data) 
        self.assertTrue(data["success"]) 
        self.assertTrue(
            Reservation.objects.filter(driver=self.driver, status="Confirmed").exists()
        )
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, "Reserved")

    def test_create_reservation_blocked_when_active_reservation_exists(self):
        existing_slot = make_slot(self.lot, "B202", "Standard", "Reserved")
        make_reservation(self.driver, existing_slot, self.lot, status="Confirmed")

        self.client.force_login(self.driver)
        response = self.client.post(reverse("reservation_create"), {
            "lot": self.lot.pk,
            "slot_id": self.slot.pk,
            "start_time": (self.now + timezone.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"),
            "end_time": (self.now + timezone.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M"),
        })
        self.assertEqual(response.status_code, 400)

    def test_create_reservation_without_permission_is_forbidden(self):
        user = make_driver(email="noperm@example.com")   
        self.client.force_login(user)
        response = self.client.post(reverse("reservation_create"), {
            "lot": self.lot.pk,
            "slot_id": self.slot.pk,
            "start_time": (self.now + timezone.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M"),
            "end_time": (self.now + timezone.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M"),
        })
        self.assertEqual(response.status_code, 403)

    def test_cancel_confirmed_reservation_succeeds(self):
        reservation = make_reservation(self.driver, self.slot, self.lot, status="Confirmed")
        self.client.force_login(self.driver)
        url = reverse("reservation_cancel", args=[reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        reservation.refresh_from_db()
        self.assertEqual(reservation.status, "Cancelled")
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, "Available")

    def test_cancel_another_drivers_reservation_returns_404(self):
        other_driver = make_driver(email="other@example.com")
        reservation = make_reservation(other_driver, self.slot, self.lot, status="Confirmed")
        self.client.force_login(self.driver)
        url = reverse("reservation_cancel", args=[reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 404)

class CheckInCRUDTest(TestCase):

    def setUp(self):
        self.client = Client()

        self.staff = User.objects.create_user(
            email="staff@example.com",
            full_name="Staff User",
            password="testpass123",
        )
        self.staff.user_permissions.set(
            Permission.objects.filter(codename="change_reservation")
        )

        self.lot = make_lot()
        self.slot = make_slot(self.lot, "C303", "Standard", "Reserved")
        self.driver = make_driver(email="manager@example.com")
        self.reservation = make_reservation(
            self.driver, self.slot, self.lot, status="Confirmed"
        )

    def test_checkin_confirmed_reservation_succeeds(self):
        self.client.force_login(self.staff)
        url = reverse("reservation_checkin", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.status, "Checked In")
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, "Occupied")

    def test_checkin_already_checked_in_reservation_fails(self):
        self.reservation.status = "Checked In"
        self.reservation.save()
        self.client.force_login(self.staff)
        url = reverse("reservation_checkin", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["success"])

    def test_cancel_checkin_confirmed_reservation_succeeds(self):
        self.client.force_login(self.staff)
        url = reverse("cancel_checkin", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"])
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.status, "Cancelled")
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, "Available")

    def test_cancel_checkin_non_confirmed_reservation_returns_404(self):
        self.reservation.status = "Checked In"
        self.reservation.save()
        self.client.force_login(self.staff)
        url = reverse("cancel_checkin", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 404)


class CheckOutCRUDTest(TestCase):

    def setUp(self):
        self.client = Client()

        self.staff = baker.make(User)
        self.staff.user_permissions.set(
            Permission.objects.filter(codename="change_reservation")
        )

        self.lot = make_lot()
        self.slot = make_slot(self.lot, "D404", "Standard", "Occupied")
        self.manager = make_driver(email="manager@example.com")
        make_pricing("Standard", Decimal("50.00"))

        self.reservation = make_reservation(
            self.manager, self.slot, self.lot, status="Checked In"
        )
        self.reservation.actual_checkin_time = timezone.now() - timezone.timedelta(hours=2)
        self.reservation.save()

    def test_checkout_checked_in_reservation_succeeds(self):
        self.client.force_login(self.staff)
        url = reverse("reservation_checkout", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 200)
        self.reservation.refresh_from_db()
        self.assertEqual(self.reservation.status, "Checked Out")
        self.slot.refresh_from_db()
        self.assertEqual(self.slot.status, "Available")

    def test_checkout_confirmed_reservation_fails(self):
        self.reservation.status = "Confirmed"
        self.reservation.save()
        self.client.force_login(self.staff)
        url = reverse("reservation_checkout", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 400)

    def test_checkout_without_permission_is_forbidden(self):
        user = make_driver(email="nopermperm@example.com")
        self.client.force_login(user)
        url = reverse("reservation_checkout", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 403)
        self.reservation.refresh_from_db()
        self.assertNotEqual(self.reservation.status, "Checked Out")

# @override_settings(
#     task_always_eager=True,
#     task_eager_propagates=True,
#     EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
# )
class ExpiryWarningTaskTest(TestCase):

    def setUp(self):
        self.driver = User.objects.create(
            full_name= fake.name(),
            email= fake.email(),
            password = fake.password(),
        )

        self.lot = ParkingLot.objects.create(
            name="Lot A",
            address="Chennai",
            capacity=50,
        )

        self.slot = ParkingSlot.objects.create(
            lot=self.lot,
            slot_number="A101",
            slot_type="Standard",
            status="Occupied",
        )

    def test_send_expiry_warning_email(self):

        reservation = Reservation.objects.create(
            driver=self.driver,
            lot=self.lot,
            slot=self.slot,
            status="Checked In",
            email_sent=False,
            start_time=timezone.now(),
            end_time=timezone.now() + timedelta(minutes=15),
        )

        send_expiry_warnings()
        reservation.refresh_from_db()
        self.assertTrue(reservation.email_sent)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("expires in 15 minutes", mail.outbox[0].subject)

# @override_settings(
#     task_always_eager=True,
#     task_eager_propagates=True,
#     EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# )
class BookingConfirmationTaskTest(TestCase):

    def setUp(self):

        self.driver = User.objects.create(
            full_name= fake.name(),
            email= fake.email(),
            password = fake.password()
        )

        self.lot = ParkingLot.objects.create(
            name="Lot A",
            address="Chennai",
            capacity=50,
        )

        self.slot = ParkingSlot.objects.create(
            lot=self.lot,
            slot_number="A101",
            slot_type="Standard",
            status="Available",
        )

    def test_send_booking_confirmation(self):

        reservation = Reservation.objects.create(
            driver=self.driver,
            lot=self.lot,
            slot=self.slot,
            vehicle_type="SUV",
            status="Reserved",
            start_time=timezone.now(),
            end_time=timezone.now() + timedelta(hours=2),
            pin="123456",
        )

        send_booking_confirmation(reservation.id)

        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.subject, "Booking Confirmed")
        self.assertIn("123456", email.body)

# @override_settings(
#     task_always_eager=True,
#     task_eager_propagates=True,
#     EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# )
class CheckoutReceiptTaskTest(TestCase):

    def setUp(self):

        self.driver = User.objects.create(
            full_name= fake.name(),
            email= fake.email(),
            password = fake.password()
        )

        self.lot = ParkingLot.objects.create(
            name="Lot A",
            address="Chennai",
            capacity=50,
        )

        self.slot = ParkingSlot.objects.create(
            lot=self.lot,
            slot_number="A101",
            slot_type="Standard",
            status="Occupied",
        )

    def test_send_checkout_receipt(self):

        checkin = timezone.now() - timedelta(hours=3)
        checkout = timezone.now()

        reservation = Reservation.objects.create(
            driver=self.driver,
            lot=self.lot,
            slot=self.slot,
            status="Checked Out",
            start_time=checkin,
            end_time=checkout,
            actual_checkin_time=checkin,
            actual_checkout_time=checkout,
            final_fee=300,
        )

        send_checkout_receipt(reservation.id)
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.subject, "Your Checkout Receipt")
        self.assertIn("300", email.body)
