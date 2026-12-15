from decimal import Decimal
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from .models import PlanPlazo, Cliente, Prestamo
from .forms import RegistroClienteForm, SolicitudPrestamoForm


def inicio(request):
    """Página principal con simulador interactivo de préstamos."""
    planes = PlanPlazo.objects.filter(activo=True).order_by('semanas')
    return render(request, 'prestamos/inicio.html', {
        'planes': planes,
    })


def registro(request):
    """Registro de nuevos clientes con inicio de sesión automático hacia panel_cliente."""
    if request.user.is_authenticated:
        if request.user.is_staff or request.user.is_superuser:
            return redirect('/admin/')
        return redirect('panel_cliente')

    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, f"¡Bienvenido a CrediWeb, {usuario.first_name}! Tu cuenta ha sido creada.")
            return redirect('panel_cliente')
    else:
        form = RegistroClienteForm()

    return render(request, 'prestamos/registro.html', {
        'form': form,
    })


@login_required
def panel_cliente(request):
    """Panel del cliente: solicitud de préstamo (sin clave de elector) y estado de cuenta."""
    # Si es administrador o staff, redirige al panel administrativo
    if request.user.is_staff or request.user.is_superuser:
        return redirect('/admin/')

    # Obtiene o crea el perfil de Cliente vinculado al usuario
    cliente, _ = Cliente.objects.get_or_create(
        usuario=request.user,
        defaults={'telefono': ''}
    )

    prestamo_actual = cliente.prestamos.filter(estado__in=['PENDIENTE', 'ACTIVO']).first()
    historial_prestamos = cliente.prestamos.exclude(
        pk=prestamo_actual.pk if prestamo_actual else None
    )
    pagos = prestamo_actual.pagos.all() if prestamo_actual else []

    if request.method == 'POST':
        if prestamo_actual:
            messages.warning(request, "Ya tienes una solicitud pendiente o un préstamo activo en curso.")
            return redirect('panel_cliente')

        form = SolicitudPrestamoForm(request.POST, request.FILES)
        if form.is_valid():
            cliente.direccion = form.cleaned_data['direccion']
            cliente.save()

            prestamo = form.save(commit=False)
            prestamo.cliente = cliente
            prestamo.save()

            messages.success(
                request,
                "¡Tu solicitud de préstamo fue enviada con éxito! Un asesor revisará tu INE y te responderá pronto."
            )
            return redirect('panel_cliente')
    else:
        form = SolicitudPrestamoForm(initial={'direccion': cliente.direccion or ''})

    return render(request, 'prestamos/panel_cliente.html', {
        'cliente': cliente,
        'prestamo_actual': prestamo_actual,
        'historial_prestamos': historial_prestamos,
        'pagos': pagos,
        'form': form,
    })