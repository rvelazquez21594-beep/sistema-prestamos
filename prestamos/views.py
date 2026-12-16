from decimal import Decimal
from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.contrib import messages
from django.urls import reverse
from .models import PlanPlazo, Cliente, Prestamo, Pago
from .forms import RegistroClienteForm, SolicitudPrestamoForm


class CustomLoginView(LoginView):
    template_name = 'prestamos/login.html'

    def get_success_url(self):
        user = self.request.user
        if user.is_staff or user.is_superuser:
            return reverse('admin:index')
        return reverse('panel_cliente')


def inicio(request):
    planes = PlanPlazo.objects.filter(activo=True).order_by('semanas')
    return render(request, 'prestamos/inicio.html', {'planes': planes})


def registro_cliente(request):
    if request.user.is_authenticated:
        if request.user.is_staff or request.user.is_superuser:
            return redirect('admin:index')
        return redirect('panel_cliente')

    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '¡Cuenta creada con éxito! Ya puedes solicitar tu préstamo.')
            return redirect('panel_cliente')
    else:
        form = RegistroClienteForm()

    return render(request, 'prestamos/registro.html', {'form': form})


@login_required
def panel_cliente(request):
    if request.user.is_staff or request.user.is_superuser:
        return redirect('admin:index')

    cliente, _ = Cliente.objects.get_or_create(
        usuario=request.user,
        defaults={'telefono': ''}
    )

    prestamo_actual = cliente.prestamos.filter(
        estado__in=['ACTIVO', 'PENDIENTE']
    ).order_by('-fecha_solicitud').first()

    ultimo_rechazo = cliente.prestamos.filter(
        estado='RECHAZADO'
    ).order_by('-fecha_solicitud').first()

    historial = cliente.prestamos.exclude(
        id=prestamo_actual.id if prestamo_actual else None
    ).order_by('-fecha_solicitud')

    pagos_actuales = Pago.objects.none()
    monto_pagado = Decimal('0.00')
    porcentaje_progreso = 0

    if prestamo_actual:
        pagos_actuales = Pago.objects.filter(
            prestamo=prestamo_actual
        ).order_by('numero_semana', '-fecha_pago')

        monto_pagado = prestamo_actual.monto_total - prestamo_actual.saldo_pendiente
        if monto_pagado < Decimal('0.00'):
            monto_pagado = Decimal('0.00')

        if prestamo_actual.monto_total > 0:
            porcentaje_progreso = round(
                float((monto_pagado / prestamo_actual.monto_total) * 100), 1
            )

    if request.method == 'POST' and not prestamo_actual:
        form = SolicitudPrestamoForm(request.POST, request.FILES)
        if form.is_valid():
            nuevo_prestamo = form.save(commit=False)
            nuevo_prestamo.cliente = cliente
            nuevo_prestamo.save()
            messages.success(request, 'Tu solicitud de préstamo fue enviada y está en revisión.')
            return redirect('panel_cliente')
    else:
        form = SolicitudPrestamoForm()

    context = {
        'cliente': cliente,
        'prestamo_actual': prestamo_actual,
        'pagos_actuales': pagos_actuales,
        'monto_pagado': monto_pagado,
        'porcentaje_progreso': porcentaje_progreso,
        'ultimo_rechazo': ultimo_rechazo,
        'historial': historial,
        'form': form,
    }
    return render(request, 'prestamos/panel_cliente.html', context)


@login_required
def solicitar_prestamo(request):
    if request.user.is_staff or request.user.is_superuser:
        return redirect('admin:index')

    cliente, _ = Cliente.objects.get_or_create(
        usuario=request.user,
        defaults={'telefono': ''}
    )

    if cliente.prestamos.filter(estado__in=['ACTIVO', 'PENDIENTE']).exists():
        messages.warning(request, 'Ya tienes una solicitud pendiente o un préstamo activo.')
        return redirect('panel_cliente')

    planes = PlanPlazo.objects.filter(activo=True).order_by('semanas')

    if request.method == 'POST':
        form = SolicitudPrestamoForm(request.POST, request.FILES)
        if form.is_valid():
            prestamo = form.save(commit=False)
            prestamo.cliente = cliente
            prestamo.save()
            messages.success(request, 'Tu solicitud de préstamo fue enviada y está en revisión.')
            return redirect('panel_cliente')
    else:
        form = SolicitudPrestamoForm()

    return render(request, 'prestamos/solicitar.html', {
        'form': form,
        'planes': planes,
    })
registro = registro_cliente