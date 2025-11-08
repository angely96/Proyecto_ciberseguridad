import logging
from datetime import datetime

from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic import FormView
from django.conf import settings

from .forms import SignUpForm

# Logger para eventos de seguridad
security_logger = logging.getLogger("security")

# Política de throttling: número de fallos => segundos de bloqueo
THROTTLE_THRESHOLDS = [
    (8, 600),   # 8 fallos -> 10 min
    (5, 120),   # 5 fallos -> 2 min
]

def _throttle_key(request, username_input: str) -> str:
    ip = request.META.get('REMOTE_ADDR', 'unknown')
    return f"login:{username_input}:{ip}"

def _is_blocked(key: str):
    """
    Devuelve (bloqueado_bool, segundos_restantes).
    """
    until_ts = cache.get(f"{key}:block_until")
    if not until_ts:
        return False, 0
    now = datetime.utcnow().timestamp()
    if now < until_ts:
        return True, int(until_ts - now)
    # limpiar bloqueo expirado
    cache.delete(f"{key}:block_until")
    cache.delete(f"{key}:fails")
    return False, 0

def _register_fail_and_maybe_block(key: str):
    """
    Incrementa fallos, y si supera umbrales, aplica bloqueo.
    Retorna (total_fallos, segundos_de_bloqueo_activado).
    """
    fails = cache.get(f"{key}:fails", 0) + 1
    cache.set(f"{key}:fails", fails, 3600)  # recordamos por 1h

    block_seconds = 0
    for thr, seconds in THROTTLE_THRESHOLDS:
        if fails >= thr:
            block_seconds = max(block_seconds, seconds)
    if block_seconds > 0:
        until = datetime.utcnow().timestamp() + block_seconds
        cache.set(f"{key}:block_until", until, block_seconds)
    return fails, block_seconds

def _reset_failures(key: str):
    cache.delete(f"{key}:fails")
    cache.delete(f"{key}:block_until")

class SecureLoginView(LoginView):
    """
    Vista de login que permite username o email (gracias al backend),
    y aplica throttling por intentos fallidos usando cache.
    """
    template_name = "registration/login.html"

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST":
            username_input = request.POST.get('username', '')
            key = _throttle_key(request, username_input)
            blocked, remaining = _is_blocked(key)
            if blocked:
                messages.error(request, f"Demasiados intentos. Intenta nuevamente en {remaining} segundos.")
                security_logger.warning(
                    f"LOGIN BLOQUEADO user_input={username_input} remaining={remaining}s ip={request.META.get('REMOTE_ADDR')}"
                )
                return redirect('login')
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse_lazy('dashboard')

    def form_valid(self, form):
        # login ok => limpiar contador
        username_input = self.request.POST.get('username', '')
        key = _throttle_key(self.request, username_input)
        _reset_failures(key)

        security_logger.info(
            f"LOGIN OK user={form.get_user().username} ip={self.request.META.get('REMOTE_ADDR')}"
        )
        return super().form_valid(form)

    def form_invalid(self, form):
        username_input = self.request.POST.get('username', '')
        key = _throttle_key(self.request, username_input)
        fails, blocked_for = _register_fail_and_maybe_block(key)

        msg = "Usuario o contraseña inválidos."
        if blocked_for > 0:
            msg += f" Cuenta bloqueada por {blocked_for} segundos."
        messages.error(self.request, msg)

        security_logger.warning(
            f"LOGIN FAIL user_input={username_input} fails={fails} block={blocked_for}s ip={self.request.META.get('REMOTE_ADDR')}"
        )
        return super().form_invalid(form)

class SignUpView(FormView):
    template_name = "accounts/register.html"
    form_class = SignUpForm
    success_url = reverse_lazy('dashboard')

    def form_valid(self, form):
        # 1) Crear el usuario
        user = form.save(commit=True)

        # 2) Autenticar con las credenciales recién creadas
        raw_password = form.cleaned_data.get("password1")
        auth_user = authenticate(self.request, username=user.username, password=raw_password)

        # 3) Hacer login especificando backend si es necesario
        if auth_user is not None and getattr(auth_user, 'backend', None):
            # Si authenticate ya fijó el backend
            login(self.request, auth_user)
        elif auth_user is not None:
            # authenticate devolvió user pero sin atributo backend (raro)
            login(self.request, auth_user, backend=settings.AUTHENTICATION_BACKENDS[0])
        else:
            # Fallback: loguear el user recién creado con el primer backend configurado
            login(self.request, user, backend=settings.AUTHENTICATION_BACKENDS[0])

        messages.success(self.request, "Registro exitoso. ¡Bienvenido!")
        security_logger.info(
            f"REGISTER OK user={user.username} email={user.email} ip={self.request.META.get('REMOTE_ADDR')}"
        )
        return super().form_valid(form)

@login_required
def dashboard(request):
    return render(request, "accounts/dashboard.html")
