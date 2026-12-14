from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import LoginCorreoForm

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('registro/', views.registro, name='registro'),
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='prestamos/login.html',
            authentication_form=LoginCorreoForm
        ),
        name='login'
    ),
    path('logout/', auth_views.LogoutView.as_view(next_page='inicio'), name='logout'),
    path('mi-cuenta/', views.panel_cliente, name='panel_cliente'),
]