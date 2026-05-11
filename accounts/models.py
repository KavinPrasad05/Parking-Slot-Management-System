from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager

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

class CustomUser(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = ( 
        ("ADMIN", "Admin"), 
        ("MANAGER", "Parking Manager"), 
        ("DRIVER", "Driver"),
    )
    VEHICLE_CHOICES = ( 
        ("SEDAN", "Sedan"), 
        ("SUV", "SUV"), 
        ("HATCHBACK", "Hatchback"), 
        ("BIKE", "Bike"),
        ("TRUCK", "Truck"), 
    )
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=50)
    role = models.CharField(max_length=50, choices=ROLE_CHOICES)
    license_plate = models.CharField(max_length=50, blank=True, null=True)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_CHOICES, blank=True, null=True)

    objects = CustomUserManager()
    USERNAME_FIELD = "email" 
    REQUIRED_FIELDS = ["full_name"]

    is_active = models.BooleanField(default=True)
    is_staff  = models.BooleanField(default=False)

    def __str__(self): 
        return self.email 
    
    @property 
    def is_admin(self): 
        return self.role == "ADMIN" 
    @property 
    def is_manager(self): 
        return self.role == "MANAGER" 
    @property 
    def is_driver(self): 
        return self.role == "DRIVER"