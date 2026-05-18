from django.shortcuts import render
from django.contrib.auth.views import LoginView as BaseLoginView, LogoutView as BaseLogoutView
from django.views.generic import CreateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy

from .forms import RegisterForm, LoginForm

class RegisterView(CreateView):

    template_name = "accounts/register.html"
    form_class = RegisterForm
    success_url = reverse_lazy("login")
    
class LoginView(BaseLoginView):

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    
    def get_success_url(self):
        user = self.request.user
        if user.groups.filter(name="Driver").exists():
            return reverse_lazy("reservation_list")
        elif user.groups.filter(name="Parking Manager").exists():
            return reverse_lazy("checkin_checkout")
        return reverse_lazy("dashboard")

class DashboardView(LoginRequiredMixin,TemplateView):

    template_name = "accounts/dashboard.html"

class LogoutView(BaseLogoutView):
    pass