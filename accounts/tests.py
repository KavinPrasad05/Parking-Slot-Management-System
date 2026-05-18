from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model
from .forms import RegisterForm, LoginForm
from faker import Faker

fake = Faker()
CustomUser = get_user_model()

def make_user(group = None, password = "Strong@123", email=None, full_name=None):
    email = email or fake.unique.email()
    full_name = full_name or fake.name()
    user = CustomUser.objects.create_user(email=email, full_name= full_name, password=password)
    if group:
        user.groups.add(group)
    return user

class CustomUserModelTest(TestCase):
    def test_create_user_positive(self):
        email = fake.unique.email()
        full_name = fake.name()
        user = make_user(email = email, full_name = full_name)

        self.assertEqual(user.email, email)
        self.assertEqual(user.full_name, full_name)
        self.assertTrue(user.check_password("Strong@123"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_user_without_email(self):
        with self.assertRaises(ValueError):
            user = CustomUser.objects.create_user(
                email="",
                full_name = fake.name(),
                password=fake.password()
            )

class RegisterFormtest(TestCase):
    def setUp(self):
        self.driver_group = make_group("Driver")
        self.manager_group = make_group("Parking Manager")
        self.admin_group = make_group("Admin")
        self.password = "Strong@123"

    def get_valid_driver_data(self):
        return {
            "full_name": fake.name(),
            "email": fake.unique.email(),
            "role": self.driver_group.pk,
            "password1": self.password,
            "password2": self.password,
            "license_plate":  fake.bothify(text="TN##AA####"),
            "vehicle_type": "SEDAN",
        }
    def get_valid_manager_data(self):
        return {
            "full_name":     fake.name(),
            "email": fake.unique.email(),
            "role": self.manager_group.pk,
            "password1": self.password,
            "password2": self.password,
            "license_plate": "",
            "vehicle_type":  "",
        }
    
    def test_valid_driver_form_creates_user(self):
        data = self.get_valid_driver_data()
        form = RegisterForm(data=data)
        self.assertTrue(form.is_valid())
    
    def test_driver_is_added_to_driver_group(self):
        form = RegisterForm(data=self.get_valid_driver_data())
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertTrue(user.groups.filter(name="Driver").exists())

    def test_valid_manager_form_is_valid(self):
        form = RegisterForm(data=self.get_valid_manager_data())
        self.assertTrue(form.is_valid())
    
    def test_empty_email_is_invalid(self):
        data = self.get_valid_driver_data()
        data["email"] = ""
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
    
    def test_duplicate_email_is_invalid(self):
        existing_user = make_user()
        data = self.get_valid_driver_data()
        data["email"] = existing_user.email
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
    
    def test_driver_without_vehicle_type_is_invalid(self):
        data = self.get_valid_driver_data()
        data["vehicle_type"] = ""
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("vehicle_type", form.errors)
    
    def test_empty_role_is_invalid(self):
        data = self.get_valid_driver_data()
        data["role"] = ""
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("role", form.errors)
    
    def test_numeric_only_password_is_invalid(self):
        data = self.get_valid_driver_data()
        data["password1"] = "12345678"
        data["password2"] = "12345678"
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
    
class LoginFormTest(TestCase):
    def setUp(self):
        self.password = fake.password()
        self.user = make_user(password=self.password)

    def get_valid_login_data(self):
        return {
            "username": self.user.email,
            "password":self.password
        } 

    def test_login_form_accepts_valid_credentials(self):
        form = LoginForm(data = self.get_valid_login_data())
        self.assertTrue(form.is_valid())
    
    def test_empty_email_is_invalid(self):
        form = LoginForm(request=None, data={
            "username": "",
            "password": self.password,
        })
        self.assertFalse(form.is_valid())

    def test_invalid_email_is_invalid(self):
        data = self.get_valid_login_data()
        data["username"] = "Invalidemail"
        form = LoginForm(data=data)
        self.assertFalse(form.is_valid())  
    
    def test_empty_password_is_invalid(self):
        form = LoginForm(request=None, data={
            "username": self.user.email,
            "password": "",
        })
        self.assertFalse(form.is_valid())