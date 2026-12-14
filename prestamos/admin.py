from django.contrib import admin
from .models import PlanPlazo, Cliente, Prestamo, Pago


@admin.register(PlanPlazo)
class PlanPlazoAdmin(admin.ModelAdmin):
    list_display = ('semanas', 'tasa_interes', 'activo')
    list_editable = ('tasa_interes', 'activo')


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'identificacion', 'telefono', 'fecha_registro')
    search_fields = ('usuario__username', 'usuario__first_name', 'usuario__last_name', 'identificacion')


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = ('id', 'cliente', 'monto_solicitado', 'semanas_pactadas', 'tasa_aplicada', 'pago_semanal', 'saldo_pendiente', 'estado')
    list_filter = ('estado', 'semanas_pactadas')
    search_fields = ('cliente__usuario__username', 'cliente__identificacion')
    readonly_fields = ('semanas_pactadas', 'tasa_aplicada', 'monto_total', 'pago_semanal', 'saldo_pendiente', 'fecha_solicitud')


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('id', 'prestamo', 'numero_semana', 'monto_abonado', 'fecha_pago', 'referencia')
    list_filter = ('fecha_pago',)

# Register your models here.
