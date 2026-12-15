from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import PlanPlazo, Prestamo, Pago
from .forms import RegistroClienteForm, SolicitudPrestamoForm


def inicio(request):
    planes = PlanPlazo.objects.filter(activo=True)
    return render(request, 'prestamos/inicio.html', {'planes': planes})


def registro(request):
    monto_sim = request.GET.get('monto') or request.POST.get('monto_sim', '')
    plan_sim = request.GET.get('plan') or request.POST.get('plan_sim', '')

    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, "¡Cuenta creada con éxito! Bienvenido a CrediWeb.")
            if monto_sim and plan_sim:
                return redirect(f"/mi-cuenta/?monto={monto_sim}&plan={plan_sim}")
            return redirect('panel_cliente')
    else:
        form = RegistroClienteForm()

    return render(request, 'prestamos/registro.html', {
        'form': form,
        'monto_sim': monto_sim,
        'plan_sim': plan_sim,
    })


@login_required
def panel_cliente(request):
    if not hasattr(request.user, 'perfil_cliente'):
        messages.warning(request, "Tu usuario es administrativo y no tiene perfil de cliente.")
        return redirect('/admin/')

    cliente = request.user.perfil_cliente
    prestamo_actual = Prestamo.objects.filter(
        cliente=cliente,
        estado__in=['PENDIENTE', 'ACTIVO']
    ).first()
    historial = Prestamo.objects.filter(
        cliente=cliente,
        estado__in=['LIQUIDADO', 'RECHAZADO']
    )

    # Verifica si la solicitud más reciente del cliente fue rechazada
    ultimo_prestamo = Prestamo.objects.filter(cliente=cliente).first()
    ultimo_rechazo = ultimo_prestamo if (not prestamo_actual and ultimo_prestamo and ultimo_prestamo.estado == 'RECHAZADO') else None

    pagos_actuales = []
    monto_pagado = 0
    porcentaje_progreso = 0

    if prestamo_actual:
        pagos_actuales = Pago.objects.filter(prestamo=prestamo_actual)
        monto_pagado = prestamo_actual.monto_total - prestamo_actual.saldo_pendiente
        if prestamo_actual.monto_total > 0:
            porcentaje_progreso = int((monto_pagado / prestamo_actual.monto_total) * 100)

    if request.method == 'POST':
        if prestamo_actual:
            messages.error(request, "Ya tienes un préstamo activo o pendiente de aprobación.")
            return redirect('panel_cliente')

        form = SolicitudPrestamoForm(request.POST, request.FILES)
        if form.is_valid():
            cliente.identificacion = form.cleaned_data['identificacion']
            cliente.direccion = form.cleaned_data['direccion']
            cliente.save()

            prestamo = form.save(commit=False)
            prestamo.cliente = cliente
            prestamo.save()
            messages.success(request, "¡Solicitud enviada correctamente! Quedó registrada en estado Pendiente.")
            return redirect('panel_cliente')
    else:
        datos_iniciales = {
            'identificacion': cliente.identificacion,
            'direccion': cliente.direccion,
        }
        monto_get = request.GET.get('monto')
        plan_get = request.GET.get('plan')
        if monto_get:
            datos_iniciales['monto_solicitado'] = monto_get
        if plan_get:
            datos_iniciales['plan'] = plan_get

        form = SolicitudPrestamoForm(initial=datos_iniciales)

    return render(request, 'prestamos/panel_cliente.html', {
        'cliente': cliente,
        'prestamo_actual': prestamo_actual,
        'ultimo_rechazo': ultimo_rechazo,
        'pagos_actuales': pagos_actuales,
        'monto_pagado': monto_pagado,
        'porcentaje_progreso': porcentaje_progreso,
        'historial': historial,
        'form': form,
    })