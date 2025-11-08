from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import SignUpView, SecureLoginView, dashboard

urlpatterns = [
    path('login/', SecureLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),  # POST (evita 405)
    path('register/', SignUpView.as_view(), name='register'),
    path('', dashboard, name='dashboard'),
]
