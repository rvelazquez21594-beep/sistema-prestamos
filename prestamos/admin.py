from django.contrib import admin
from django.utils import timezone
from django.utils.html import format_html
from .models import PlanPlazo, Cliente, Prestamo, Pago


@admin.register(PlanPlazo)
class PlanPlazoAdmin(admin.ModelAdmin):
    list_display = ('semanas', 'tasa_interes', 'activo')
    list_editable = ('tasa_interes', 'activo')


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = (
        'nombre_completo',
        'correo_electronico',
        'telefono',
        'identificacion',
        'estado_crediticio',
        'fecha_registro',
    )
    search_fields = (
        'usuario__first_name',
        'usuario__last_name',
        'usuario__email',
        'telefono',
        'identificacion',
    )
    list_filter = ('fecha_registro',)
    readonly_fields = ('fecha_registro',)

    @admin.display(description='Nombre completo', ordering='usuario__first_name')
    def nombre_completo(self, obj):
        return obj.usuario.get_full_name() or obj.usuario.username

    @admin.display(description='Correo electrónico', ordering='usuario__email')
    def correo_electronico(self, obj):
        return obj.usuario.email

    @admin.display(description='Estado del cliente')
    def estado_crediticio(self, obj):
        prestamo_activo = obj.prestamos.filter(estado='ACTIVO').first()
        if prestamo_activo:
            # Calcula semanas esperadas desde la fecha de aprobación
            fecha_base = prestamo_activo.fecha_aprobacion or prestamo_activo.fecha_solicitud
            dias_transcurridos = (timezone.now() - fecha_base).days
            semanas_esperadas = min(prestamo_activo.semanas_pactadas, max(0, dias_transcurridos // 7))
            pagos_realizados = prestamo_activo.pagos.count()

            if pagos_realizados < semanas_esperadas:
                atraso = semanas_esperadas - pagos_realizados
                return format_html(
                    '<span style="background:#dc3545;color:#fff;padding:3px 9px;border-radius:10px;font-weight:600;">'
                    'En mora ({} sem.)</span>',
                    atraso
                )
            return format_html(
                '<span style="background:#198754;color:#fff;padding:3px 9px;border-radius:10px;font-weight:600;">'
                'Al corriente</span>'
            )

        if obj.prestamos.filter(estado='PENDIENTE').exists():
            return format_html(
                '<span style="background:#ffc107;color:#212529;padding:3px 9px;border-radius:10px;font-weight:600;">'
                'Solicitud pendiente</span>'
            )

        return format_html(
            '<span style="background:#6c757d;color:#fff;padding:3px 9px;border-radius:10px;font-weight:600;">'
            'Sin préstamo</span>'
        )


@admin.register(Prestamo)
class PrestamoAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'cliente',
        'monto_solicitado',
        'semanas_pactadas',
        'pago_semanal',
        'saldo_pendiente',
        'ver_ine_link',
        'estado',
        'fecha_solicitud',
    )
    list_filter = ('estado', 'semanas_pactadas', 'fecha_solicitud')
    search_fields = (
        'cliente__usuario__first_name',
        'cliente__usuario__last_name',
        'cliente__usuario__email',
        'cliente__identificacion',
    )
    readonly_fields = (
        'semanas_pactadas',
        'tasa_aplicada',
        'monto_total',
        'pago_semanal',
        'saldo_pendiente',
        'fecha_solicitud',
        'vista_previa_ine',
    )
    fields = (
        'cliente',
        'plan',
        'monto_solicitado',
        'motivo',
        'archivo_ine',
        'vista_previa_ine',
        'estado',
        'motivo_rechazo',
        'fecha_aprobacion',
        'semanas_pactadas',
        'tasa_aplicada',
        'monto_total',
        'pago_semanal',
        'saldo_pendiente',
        'fecha_solicitud',
    )

    @admin.display(description='INE')
    def ver_ine_link(self, obj):
        if obj.archivo_ine:
            return format_html('<a href="{}" target="_blank">Ver INE</a>', obj.archivo_ine.url)
        return "Sin archivo"

    @admin.display(description='Vista previa del documento INE')
    def vista_previa_ine(self, obj):
        if not obj.archivo_ine:
            return "El cliente no adjuntó archivo."
        url = obj.archivo_ine.url
        if url.lower().endswith('.pdf'):
            return format_html('<a href="{}" target="_blank" class="button">Abrir PDF de INE</a>', url)
        return format_html(
            '<a href="{}" target="_blank"><img src="{}" style="max-height:220px;border:1px solid #ccc;border-radius:6px;" /></a>',
            url,
            url
        )

    def save_model(self, request, obj, form, change):
        # Registra automáticamente la fecha de aprobación si pasa a ACTIVO sin fecha
        if obj.estado == 'ACTIVO' and not obj.fecha_aprobacion:
            obj.fecha_aprobacion = timezone.now()
        super().save_model(request, obj, form, change)


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('id', 'prestamo', 'numero_semana', 'monto_abonado', 'fecha_pago', 'referencia')
    list_filter = ('fecha_pago',)
    search_fields = ('prestamo__cliente__usuario__first_name', 'prestamo__cliente__usuario__last_name', 'referencia')