from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from faker import Faker
from accounts.forms import RegisterForm, LoginForm

User = get_user_model()
fake = Faker()

class RegisterTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.url = reverse('login')
 
        self.driver_group = Group.objects.create(name='Driver')
        self.manager_group = Group.objects.create(name='Parking Manager')
        self.admin_group = Group.objects.create(name='Admin')

    def get_valid_data(self):
        return {
            'full_name': fake.name(),
            'email': fake.unique.email(),
            'role': self.driver_group.pk,
            'password1': 'Strong@123',
            'password2': 'Strong@123',
            'license_plate': fake.bothify(text='??##??####').upper(),
            'vehicle_type': 'SEDAN',
        }

    def test_valid_form_is_valid(self):
        form = RegisterForm(data=self.get_valid_data())
        self.assertTrue(form.is_valid())

    def test_saved_user_has_correct_email(self):
        data = self.get_valid_data()
        form = RegisterForm(data=data)
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.email, data['email'])

    def test_saved_user_has_correct_full_name(self):
        data = self.get_valid_data()
        form = RegisterForm(data=data)
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertEqual(user.full_name, data['full_name'])

    def test_saved_user_is_added_to_selected_group(self):
        data = self.get_valid_data()
        data['role'] = self.manager_group.pk
        form = RegisterForm(data=data)
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertTrue(user.groups.filter(name='Parking Manager').exists())

    def test_manager_does_not_require_vehicle_fields(self):
        data = self.get_valid_data()
        data['role'] = self.manager_group.pk
        data['license_plate'] = ''
        data['vehicle_type']  = ''
        form = RegisterForm(data=data)
        self.assertTrue(form.is_valid())
    
    def test_empty_full_name_is_invalid(self):
        data = self.get_valid_data()
        data['full_name'] = ''
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('full_name', form.errors)

    def test_empty_email_is_invalid(self):
        data = self.get_valid_data()
        data['email'] = ''
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_invalid_email_format_is_invalid(self):
        data = self.get_valid_data()
        data['email'] = 'not an email'
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())

    def test_duplicate_email_is_invalid(self):
        email = fake.unique.email()
        User.objects.create_user(
            email=email,
            full_name=fake.name(),
            password='Strong@123',
        )
        data = self.get_valid_data()
        data['email'] = email
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_empty_role_is_invalid(self):
        data = self.get_valid_data()
        data['role'] = ''
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('role', form.errors)

    def test_driver_without_license_plate_is_invalid(self):
        data = self.get_valid_data()
        data['license_plate'] = ''
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('license_plate', form.errors)

    def test_driver_without_vehicle_type_is_invalid(self):
        data = self.get_valid_data()
        data['vehicle_type'] = ''
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn('vehicle_type', form.errors)

    def test_empty_password_is_invalid(self):
        data = self.get_valid_data()
        data['password1'] = ''
        data['password2'] = ''
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())

    def test_short_password_is_invalid(self):
        data = self.get_valid_data()
        data['password1'] = 'abc'
        data['password2'] = 'abc'
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())

    def test_numeric_only_password_is_invalid(self):
        data = self.get_valid_data()
        data['password1'] = '12345678'
        data['password2'] = '12345678'
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())

    def test_common_password_is_invalid(self):
        data = self.get_valid_data()
        data['password1'] = 'password'
        data['password2'] = 'password'
        form = RegisterForm(data=data)
        self.assertFalse(form.is_valid())

class LoginTest(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            email=fake.unique.email(),
            full_name=fake.name(),
            password='Strong@123',
        )

    def test_login_form_accepts_valid_credentials(self):
        form = LoginForm(request=None, data={
            'username': self.user.email,
            'password': 'Strong@123',
        })
        self.assertTrue(form.is_valid())


    def test_empty_email_is_invalid(self):
        form = LoginForm(request=None, data={
            'username': '',
            'password': 'Strong@123',
        })
        self.assertFalse(form.is_valid())

    def test_invalid_email_format_is_invalid(self):
        form = LoginForm(request=None, data={
            'username': 'notanemail',
            'password': 'Strong@123',
        })
        self.assertFalse(form.is_valid())

    def test_empty_password_is_invalid(self):
        form = LoginForm(request=None, data={
            'username': self.user.email,
            'password': '',
        })
        self.assertFalse(form.is_valid())

    def test_empty_form_is_invalid(self):
        form = LoginForm(request=None, data={})
        self.assertFalse(form.is_valid())


    


