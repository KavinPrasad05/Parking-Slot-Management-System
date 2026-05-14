from django.shortcuts import render
from django.contrib.auth.views import LoginView as BaseLoginView, LogoutView as BaseLogoutView
from django.views.generic import CreateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.shortcuts import redirect

from .forms import RegisterForm, LoginForm

class RegisterView(CreateView):

    template_name = "accounts/register.html"
    form_class = RegisterForm
    success_url = reverse_lazy("login")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('lot_list')
        return super().dispatch(request, *args, **kwargs)
    
class LoginView(BaseLoginView):

    template_name = "accounts/login.html"
    authentication_form = LoginForm
    
    def get_success_url(self):
        user = self.request.user
        if user.groups.filter(name="Driver").exists():
            return reverse_lazy("reservation_list")
        return reverse_lazy("lot_list")

class DashboardView(LoginRequiredMixin,TemplateView):

    template_name = "accounts/dashboard.html"

class LogoutView(BaseLogoutView):
    pass