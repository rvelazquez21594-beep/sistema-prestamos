from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Cliente, PlanPlazo, Prestamo
from .forms import RegistroClienteForm, SolicitudPrestamoForm


def inicio(request):
    planes = PlanPlazo.objects.filter(activo=True).order_by('semanas')
    return render(request, 'prestamos/inicio.html', {'planes': planes})


def registro(request):
    if request.user.is_authenticated:
        return redirect('panel_cliente')

    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, '¡Registro exitoso! Bienvenido a CrediWeb.')
            return redirect('panel_cliente')
    else:
        form = RegistroClienteForm()

    return render(request, 'prestamos/registro.html', {'form': form})


def iniciar_sesion(request):
    if request.user.is_authenticated:
        return redirect('panel_cliente')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            usuario = form.get_user()
            login(request, usuario)
            return redirect('panel_cliente')
        else:
            messages.error(request, 'Usuario o contraseña incorrectos.')
    else:
        form = AuthenticationForm()

    return render(request, 'prestamos/login.html', {'form': form})


def cerrar_sesion(request):
    logout(request)
    return redirect('inicio')


@login_required
def panel_cliente(request):
    # Obtiene o crea el perfil Cliente asociado al usuario autenticado
    cliente, _ = Cliente.objects.get_or_create(usuario=request.user)

    # Separa estrictamente préstamos ACTIVOS de solicitudes PENDIENTES
    prestamo_activo = cliente.prestamos.filter(estado='ACTIVO').first()
    solicitud_pendiente = cliente.prestamos.filter(estado='PENDIENTE').first()

    if request.method == 'POST' and not prestamo_activo and not solicitud_pendiente:
        form = SolicitudPrestamoForm(request.POST, request.FILES)
        if form.is_valid():
            prestamo = form.save(commit=False)
            prestamo.cliente = cliente
            prestamo.estado = 'PENDIENTE'  # Garantiza que no se autorice solo
            prestamo.save()
            messages.success(request, '¡Solicitud enviada! Revisaremos tu INE a la brevedad.')
            return redirect('panel_cliente')
    else:
        form = SolicitudPrestamoForm()

    # Historial: solo préstamos ya cerrados
    historial_prestamos = cliente.prestamos.filter(
        estado__in=['LIQUIDADO', 'RECHAZADO']
    ).order_by('-fecha_solicitud')

    porcentaje_pagado = 0
    if prestamo_activo and prestamo_activo.monto_total and prestamo_activo.monto_total > 0:
        pagado = prestamo_activo.monto_total - prestamo_activo.saldo_pendiente
        porcentaje_pagado = round((pagado / prestamo_activo.monto_total) * 100, 1)

    planes = PlanPlazo.objects.filter(activo=True).order_by('semanas')

    return render(request, 'prestamos/panel_cliente.html', {
        'cliente': cliente,
        'form': form,
        'prestamo_activo': prestamo_activo,
        'solicitud_pendiente': solicitud_pendiente,
        'historial_prestamos': historial_prestamos,
        'porcentaje_pagado': porcentaje_pagado,
        'planes': planes,
    })