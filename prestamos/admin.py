from django.contrib import admin
from .models import PlanPlazo, Cliente, Prestamo, Pago


class PagoInline(admin.TabularInline):
    model = Pago
    extra = 1
    readonly_fields = ('fecha_pago',)


@admin.register(PlanPlazo)
class PlanPlazoAdmin(admin.ModelAdmin):
    list_display = ('semanas', 'tasa_interes', 'activo')
    list_editable = ('tasa_interes', 'activo')


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ('usuario', 'telefono', 'identificacion', 'fecha_registro')
    search_fields = ('usuario__first_name', 'usuario__last_name', 'usuario__email', 'identificacion')


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'cliente',
        'monto_solicitado',
        'semanas_pactadas',
        'pago_semanal',
        'saldo_pendiente',
        'estado',
        'fecha_solicitud',
    )
    list_filter = ('estado', 'semanas_pactadas')
    search_fields = ('cliente__usuario__first_name', 'cliente__usuario__last_name', 'cliente__identificacion')
    readonly_fields = ('tasa_aplicada', 'semanas_pactadas', 'monto_total', 'pago_semanal', 'fecha_solicitud')
    inlines = [PagoInline]
    actions = ['aprobar_prestamos', 'rechazar_prestamos']

    @admin.action(description="Aprobar préstamos seleccionados (cambiar a Activo)")
    def aprobar_prestamos(self, request, queryset):
       for prestamo in queryset.filter(estado='PENDIENTE'):
        prestamo.estado = 'ACTIVO'
        prestamo.save()
        
    @admin.action(description="Rechazar préstamos seleccionados")
    def rechazar_prestamos(self, request, queryset):
        queryset.filter(estado='PENDIENTE').update(estado='RECHAZADO')


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('id', 'prestamo', 'numero_semana', 'monto_abonado', 'fecha_pago', 'referencia')
    list_filter = ('fecha_pago',)
    search_fields = ('prestamo__cliente__usuario__first_name', 'referencia')