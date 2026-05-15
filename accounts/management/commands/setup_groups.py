from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from parking.models import ParkingLot, ParkingSlot, SlotPricing
from reservations.models import Reservation 
from accounts.models import CustomUser


class Command(BaseCommand):
    help = "Create groups and assign permissions"

    def handle(self, *args, **kwargs):

        lot_ct     = ContentType.objects.get_for_model(ParkingLot)
        slot_ct    = ContentType.objects.get_for_model(ParkingSlot)
        pricing_ct = ContentType.objects.get_for_model(SlotPricing)
        user_ct    = ContentType.objects.get_for_model(CustomUser)
        reservation_ct = ContentType.objects.get_for_model(Reservation)

        admin_group,   _ = Group.objects.get_or_create(name="Admin")
        manager_group, _ = Group.objects.get_or_create(name="Parking Manager")
        driver_group,  _ = Group.objects.get_or_create(name="Driver")

        admin_group.permissions.set(
            Permission.objects.filter(
                content_type__in=[lot_ct, slot_ct, pricing_ct, user_ct, reservation_ct]
            )
        )

        manager_group.permissions.set([
            Permission.objects.get(codename="view_parkinglot",   content_type=lot_ct),
            Permission.objects.get(codename="view_parkingslot",  content_type=slot_ct),
            Permission.objects.get(codename="change_parkingslot",content_type=slot_ct),
            Permission.objects.get(codename="view_slotpricing",  content_type=pricing_ct),
            Permission.objects.get(codename="view_customuser",   content_type=user_ct),
            Permission.objects.get(codename="view_reservation",  content_type=reservation_ct),
            Permission.objects.get(codename="change_reservation",content_type=reservation_ct),
        ])

        driver_group.permissions.set([
            Permission.objects.get(codename="view_parkinglot",  content_type=lot_ct),
            Permission.objects.get(codename="view_parkingslot", content_type=slot_ct),
            Permission.objects.get(codename="view_slotpricing", content_type=pricing_ct),
            Permission.objects.get(codename="add_reservation",   content_type=reservation_ct),
            Permission.objects.get(codename="view_reservation",  content_type=reservation_ct),
            Permission.objects.get(codename="change_reservation", content_type=reservation_ct),
            Permission.objects.get(codename="delete_reservation",content_type=reservation_ct),
        ])

        self.stdout.write(self.style.SUCCESS("\nGroups and permissions created successfully!\n"))
