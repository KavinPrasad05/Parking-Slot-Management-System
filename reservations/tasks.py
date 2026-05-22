from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .models import Reservation
from django.core.mail import send_mail
from django.conf import settings
from django.utils.timezone import localtime

@shared_task
def send_expiry_warnings():
    now = timezone.now()
    window_end = now + timedelta(minutes=16)
    window_start = now + timedelta(minutes=14)

    reservations = Reservation.objects.filter(
        status="Checked In",
        email_sent = False,
        end_time__gte=window_start,
        end_time__lte=window_end,
    )
    for reservation in reservations:
        
        reservation.email_sent=True
        reservation.save()
        
        body = "Your reservation is about to expire"

        send_mail(
            subject = "Your parking slot expires in 15 minutes",
            message=f"""Dear {reservation.driver.full_name},

            Your parking session is about to expire.

            Lot: {reservation.lot.name}
            Slot: {reservation.slot.slot_number}
            Expires: {localtime(reservation.end_time).strftime("%d %b %Y, %I:%M %p")}

            Please return to your vehicle or contact the parking manager.
            """,
            from_email= settings.DEFAULT_FROM_EMAIL,
            recipient_list = [reservation.driver.email]
        )

@shared_task
def send_booking_confirmation(reservation_id):

    reservation = Reservation.objects.select_related("driver", "slot", "lot").get(pk=reservation_id)
    send_mail(
        subject = "Booking Confirmed",
        message= f"""
            Dear {reservation.driver.full_name},

            Your parking reservation is confirmed.
            Lot: {reservation.lot.name}
            Slot: {reservation.slot.slot_number}
            Vehicle: {reservation.vehicle_type}
            Start: {localtime(reservation.start_time).strftime("%d %b %Y, %I:%M %p")}
            End: {localtime(reservation.end_time).strftime("%d %b %Y, %I:%M %p")}
            PIN: {reservation.pin}        
        """,
        from_email= settings.DEFAULT_FROM_EMAIL,
        recipient_list=[reservation.driver.email]

    )

@shared_task
def send_checkout_receipt(reservation_id):
    reservation = Reservation.objects.select_related("driver", "slot", "lot").get(pk=reservation_id)

    duration = reservation.actual_checkout_time - reservation.actual_checkin_time
    hours = duration.total_seconds()/3600

    send_mail(
        subject= "Your Checkout Receipt",
        message=f"""
            Dear {reservation.driver.full_name},
            Lot: {reservation.lot.name}
            Slot: {reservation.slot.slot_number}
            Checked In: {localtime(reservation.actual_checkin_time).strftime("%d %b %Y, %I:%M %p")}
            Checked Out: {localtime(reservation.actual_checkout_time).strftime("%d %b %Y,%I:%M %p")}
            Duration: {hours:.2f} hrs
            Final Receipt: ₹{reservation.final_fee}
        """,
        from_email= settings.DEFAULT_FROM_EMAIL, 
        recipient_list= [reservation.driver.email]
    )

