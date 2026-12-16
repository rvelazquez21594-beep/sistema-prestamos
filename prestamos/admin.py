from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils import timezone
from .models import PlanPlazo, Cliente, Prestamo, Pago


@admin.register(PlanPlazo)
class PlanPlazoAdmin(admin.ModelAdmin):
    list_display = ('semanas', 'tasa_interes', 'activo')
    list_editable = ('activo',)
    ordering = ('semanas',)


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = (
        'nombre_completo',
        'correo_electronico',
        'telefono',
        'estado_crediticio',
        'fecha_registro',
    )
    search_fields = ('usuario__first_name', 'usuario__last_name', 'usuario__email', 'telefono')
    list_filter = ('fecha_registro',)
    readonly_fields = ('fecha_registro',)

    @admin.display(description='Nombre completo')
    def nombre_completo(self, obj):
        nombre = f"{obj.usuario.first_name} {obj.usuario.last_name}".strip()
        return nombre if nombre else obj.usuario.username

    @admin.display(description='Correo electrónico')
    def correo_electronico(self, obj):
        return obj.usuario.email

    @admin.display(description='Estado del cliente')
    def estado_crediticio(self, obj):
        prestamos = obj.prestamos.all()

        if prestamos.filter(estado='PENDIENTE').exists():
            return format_html(
                '<span style="background-color:#f59e0b; color:#111827; padding:3px 10px; '
                'border-radius:12px; font-weight:600; font-size:12px; display:inline-block;">'
                'Solicitud pendiente</span>'
            )

        activo = prestamos.filter(estado='ACTIVO').first()
        if activo:
            en_mora = False
            if activo.fecha_aprobacion:
                dias_transcurridos = (timezone.now() - activo.fecha_aprobacion).days
                semanas_transcurridas = dias_transcurridos // 7
                pagos_realizados = activo.pagos.count()
                if semanas_transcurridas > pagos_realizados:
                    en_mora = True

            if en_mora:
                return format_html(
                    '<span style="background-color:#dc2626; color:#ffffff; padding:3px 10px; '
                    'border-radius:12px; font-weight:600; font-size:12px; display:inline-block;">'
                    'En mora</span>'
                )
            return format_html(
                '<span style="background-color:#15803d; color:#ffffff; padding:3px 10px; '
                'border-radius:12px; font-weight:600; font-size:12px; display:inline-block;">'
                'Al corriente</span>'
            )

        return format_html(
            '<span style="background-color:#6b7280; color:#ffffff; padding:3px 10px; '
            'border-radius:12px; font-weight:600; font-size:12px; display:inline-block;">'
            'Sin préstamo</span>'
        )


class PagoInline(admin.TabularInline):
    model = Pago
    extra = 1
    can_delete = False
    fields = ('monto_abonado', 'numero_semana', 'referencia', 'fecha_pago')
    readonly_fields = ('fecha_pago',)

    def has_delete_permission(self, request, obj=None):
        return False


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
    )
    list_filter = ('estado', 'semanas_pactadas')
    search_fields = ('cliente__usuario__first_name', 'cliente__usuario__last_name', 'cliente__usuario__email')
    exclude = ('ine', 'archivo_ine', 'documento_ine', 'ine_documento', 'direccion', 'direccion_completa', 'domicilio')
    readonly_fields = (
        'direccion_solicitante',
        'vista_previa_ine',
        'semanas_pactadas',
        'tasa_aplicada',
        'monto_total',
        'pago_semanal',
        'saldo_pendiente',
        'fecha_solicitud',
        'boton_registrar_pago',
    )
    def get_inlines(self, request, obj=None):
        if obj and obj.estado == 'ACTIVO':
            return [PagoInline]
        return []

    def get_fields(self, request, obj=None):
        excluidos = ('id', 'ine', 'archivo_ine', 'documento_ine', 'ine_documento', 'direccion', 'direccion_completa', 'domicilio')
        campos_modelo = [f.name for f in self.model._meta.fields if f.name not in excluidos]
        arriba = []
        for c in ('cliente', 'direccion_solicitante', 'vista_previa_ine'):
            if c in campos_modelo:
                campos_modelo.remove(c)
            arriba.append(c)
        return arriba + campos_modelo + ['boton_registrar_pago']

    @admin.display(description='Dirección completa del solicitante')
    def direccion_solicitante(self, obj):
        if not obj:
            return "—"
        for campo in ('direccion', 'direccion_completa', 'domicilio'):
            val_p = getattr(obj, campo, None)
            if val_p:
                return val_p
            if obj.cliente:
                val_c = getattr(obj.cliente, campo, None)
                if val_c:
                    return val_c
        return "No registrada"

    @admin.display(description='Acción rápida de pago')
    def boton_registrar_pago(self, obj):
        if obj and obj.pk and obj.estado == 'ACTIVO':
            url = f"{reverse('admin:prestamos_pago_add')}?prestamo={obj.id}"
            return format_html(
                '<a href="{}" style="background-color:#15803d; color:#ffffff; padding:6px 14px; '
                'border-radius:6px; font-weight:600; font-size:13px; text-decoration:none; '
                'display:inline-block;">+ Registrar pago a este préstamo</a>',
                url,
            )
        return "Disponible solo cuando el préstamo está Activo."

    @admin.display(description='Vista previa INE')
    def vista_previa_ine(self, obj):
        archivo = (
            getattr(obj, 'ine', None)
            or getattr(obj, 'archivo_ine', None)
            or getattr(obj, 'documento_ine', None)
            or getattr(obj, 'ine_documento', None)
        )
        if archivo:
            url = archivo.url
            if url.lower().endswith('.pdf'):
                return format_html('<a href="{}" target="_blank">Abrir documento INE (PDF)</a>', url)
            return format_html(
                '<a href="{}" target="_blank">'
                '<img src="{}" style="max-height:160px; border-radius:6px; border:1px solid #d1d5db;" />'
                '</a>',
                url,
                url,
            )
        return "Sin documento adjunto"


@admin.register(Pago)
class PagoAdmin(admin.ModelAdmin):
    list_display = ('prestamo', 'numero_semana', 'monto_abonado', 'referencia', 'fecha_pago', 'boton_nuevo_pago')
    list_filter = ('fecha_pago',)
    search_fields = ('prestamo__cliente__usuario__first_name', 'prestamo__cliente__usuario__last_name', 'referencia')
    readonly_fields = ('fecha_pago',)
    save_as_continue = False
    save_on_top = False

    @admin.display(description='Registrar otro pago')
    def boton_nuevo_pago(self, obj):
        if obj and obj.prestamo and obj.prestamo.estado == 'ACTIVO':
            url = f"{reverse('admin:prestamos_pago_add')}?prestamo={obj.prestamo.id}"
            return format_html(
                '<a href="{}" style="background-color:#15803d; color:#ffffff; padding:4px 10px; '
                'border-radius:6px; font-weight:600; font-size:12px; text-decoration:none; '
                'display:inline-block;">+ Registrar pago</a>',
                url,
            )
        return format_html('<span style="color:#9ca3af; font-size:12px;">Liquidado</span>')

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        prestamo_id = request.GET.get('prestamo')
        if prestamo_id:
            try:
                prestamo = Prestamo.objects.get(pk=prestamo_id)
                initial['prestamo'] = prestamo.id
                initial['monto_abonado'] = prestamo.pago_semanal
                initial['numero_semana'] = prestamo.pagos.count() + 1
            except Prestamo.DoesNotExist:
                pass
        return initial

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == 'prestamo':
            kwargs['queryset'] = Prestamo.objects.filter(estado='ACTIVO')
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def has_delete_permission(self, request, obj=None):
        return False