from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views
from accounts.forms import UsernameOrEmailPasswordResetForm  # si no usas este form, elimina la import

urlpatterns = [
    # Evita confusión: si alguien entra al reset del admin, lo mandamos al público
    path('admin/password_reset/', RedirectView.as_view(url='/password_reset/', permanent=False)),

    # Password reset (público). Si NO usas UsernameOrEmailPasswordResetForm, quita form_class.
    path('password_reset/', auth_views.PasswordResetView.as_view(
        form_class=UsernameOrEmailPasswordResetForm,
        template_name='registration/password_reset_form.html',
        email_template_name='registration/password_reset_email.html',
        subject_template_name='registration/password_reset_subject.txt',
    ), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='registration/password_reset_done.html',
    ), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='registration/password_reset_confirm.html',
    ), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='registration/password_reset_complete.html',
    ), name='password_reset_complete'),

    # Password change (para usuarios logueados)
    path('password_change/', auth_views.PasswordChangeView.as_view(
        template_name='registration/password_change_form.html',
    ), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='registration/password_change_done.html',
    ), name='password_change_done'),

    # Tu app (login, logout, register, dashboard)
    path('', include('accounts.urls')),

    # Admin
    path('admin/', admin.site.urls),
]
