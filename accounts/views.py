from django.shortcuts import render
from django.contrib.auth.views import LoginView as BaseLoginView, LogoutView as BaseLogoutView
from django.views.generic import CreateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.urls import reverse_lazy

from .forms import RegisterForm, LoginForm

class RegisterView(CreateView):

    template_name = "accounts/register.html"
    form_class = RegisterForm
    success_url = reverse_lazy("login")

    def form_valid(self, form):
        form.save()
        messages.success(
            self.request,
            "Registration successful"
        )
        return super().form_valid(form)
    
class LoginView(BaseLoginView):

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(
            self.request,
            "Login successful"
        )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("dashboard")

class DashboardView(LoginRequiredMixin,TemplateView):

    template_name = "accounts/dashboard.html"

class LogoutView(BaseLogoutView):
    pass