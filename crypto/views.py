from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import TemplateView, View
from .forms import RegistrationForm
from .models import MarketAnalysis


class Index(TemplateView):
    template_name = 'index.html'


class CreateAccount(View):
    template_name = 'create_account.html'

    def get(self, request):
        return render(request, self.template_name)

    def post(self, request):
        form = RegistrationForm({**request.POST.dict(), 'confirm_password': request.POST.get('confirm-password', '')})
        if form.is_valid():
            try:
                get_user_model().objects.create_user(username=form.cleaned_data['email'], email=form.cleaned_data['email'], password=form.cleaned_data['password'])
            except IntegrityError:
                form.add_error('email', 'Este e-mail já está cadastrado.')
            else:
                return redirect('crypto:login')
        return render(request, self.template_name, {'errors': form.errors, 'email': request.POST.get('email', '')}, status=400)


class Login(View):
    template_name = 'login.html'

    def get(self, request):
        return render(request, self.template_name, {'next': request.GET.get('next', '')})

    def post(self, request):
        email = request.POST.get('email', '').strip().casefold()
        user = authenticate(request, username=email, password=request.POST.get('password', ''))
        if user is None:
            return render(request, self.template_name, {'error': 'E-mail ou senha inválidos.', 'email': email, 'next': request.POST.get('next', '')}, status=400)
        login(request, user)
        request.session.set_expiry(60 * 60 * 24 * 14 if request.POST.get('remember') else 0)
        target = request.POST.get('next', '')
        if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
            target = reverse('crypto:assets')
        return redirect(target or 'crypto:assets')


class Logout(View):
    def post(self, request):
        logout(request)
        return redirect('crypto:index')


class Assets(LoginRequiredMixin, TemplateView):
    template_name = 'assets.html'

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), 'analyses': MarketAnalysis.objects.all(), 'public_demo': False}


class Demo(TemplateView):
    template_name = 'assets.html'

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), 'analyses': MarketAnalysis.objects.filter(is_synthetic=True), 'public_demo': True}
