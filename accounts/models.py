from django.db import models
from django.contrib.auth.models import AbstractUser, PermissionsMixin, BaseUserManager

class CustomUserManager(BaseUserManager):

    def create_user(self, email, full_name, password, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, full_name=full_name, **extra_fields )
        user.set_password(password) 
        user.save(using=self._db) 
        
        return user

    def create_superuser(self, email, full_name, password, **extra_fields):
        extra_fields.setdefault("is_staff", True) 
        extra_fields.setdefault("is_superuser", True) 
        extra_fields.setdefault("role", "ADMIN")

        return self.create_user(email, full_name, password, **extra_fields)

class CustomUser(AbstractUser):
    username = None
    full_name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    VEHICLE_CHOICES = (
        ("SEDAN", "Sedan"),
        ("SUV", "SUV"),
        ("HATCHBACK", "Hatchback"),
        ("BIKE", "Bike"),
        ("TRUCK", "Truck"),
    )
    vehicle_type = models.CharField(
        max_length=20,
        choices=VEHICLE_CHOICES,
        null=True,
        blank=True
    )
    license_plate = models.CharField(max_length=50,unique=True, blank=True, null=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = CustomUserManager()

    def __str__(self):
        return self.email