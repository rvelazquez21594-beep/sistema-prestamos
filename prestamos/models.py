from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator, FileExtensionValidator


class PlanPlazo(models.Model):
    """Configuración de plazos (32, 42 y 52 semanas) y su tasa de interés fija."""
    OPCIONES_SEMANAS = [
        (32, '32 semanas'),
        (42, '42 semanas'),
        (52, '52 semanas'),
    ]

    semanas = models.PositiveIntegerField(
        choices=OPCIONES_SEMANAS,
        unique=True,
        verbose_name="Plazo en semanas"
    )
    tasa_interes = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Porcentaje fijo total para este plazo (ej. 25.00 para 25%)",
        verbose_name="Tasa de interés fija (%)"
    )
    activo = models.BooleanField(default=True, verbose_name="Plan disponible")

    class Meta:
        verbose_name = "Plan de Plazo y Tasa"
        verbose_name_plural = "Planes de Plazos y Tasas"
        ordering = ['semanas']

    def __str__(self):
        return f"{self.semanas} semanas ({self.tasa_interes}% interés)"


class Cliente(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil_cliente')
    telefono = models.CharField(max_length=15, verbose_name="Teléfono")
    identificacion = models.CharField(max_length=18, blank=True, null=True, verbose_name="Clave de Elector (INE)")
    direccion = models.TextField(blank=True, null=True, verbose_name="Dirección completa")
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.usuario.get_full_name() or self.usuario.username}"


class Prestamo(models.Model):
    """Registro de solicitudes y préstamos activos/liquidados."""
    ESTADOS = [
        ('PENDIENTE', 'Pendiente de aprobación'),
        ('ACTIVO', 'Activo'),
        ('RECHAZADO', 'Rechazado'),
        ('LIQUIDADO', 'Liquidado'),
    ]

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.CASCADE,
        related_name='prestamos',
        verbose_name="Cliente"
    )
    plan = models.ForeignKey(
        PlanPlazo,
        on_delete=models.PROTECT,
        verbose_name="Plazo y tasa elegidos"
    )
    monto_solicitado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal('2000.00'), message="El monto mínimo a solicitar es de $2,000.00."),
            MaxValueValidator(Decimal('50000.00'), message="El monto máximo a solicitar es de $50,000.00."),
        ],
        verbose_name="Monto solicitado ($)"
    )
    motivo = models.TextField(
        default="Gastos personales",
        verbose_name="Motivo del préstamo"
    )
    archivo_ine = models.FileField(
        upload_to='ine_solicitudes/',
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(
                allowed_extensions=['jpg', 'jpeg', 'png', 'pdf'],
                message="Formato no válido. Sube tu INE en JPG, PNG o PDF."
            )
        ],
        verbose_name="Identificación oficial (INE)"
    )

    # Campos calculados y congelados al crear el préstamo
    semanas_pactadas = models.PositiveIntegerField(editable=False, verbose_name="Semanas pactadas")
    tasa_aplicada = models.DecimalField(max_digits=5, decimal_places=2, editable=False, verbose_name="Tasa aplicada (%)")
    monto_total = models.DecimalField(max_digits=10, decimal_places=2, editable=False, verbose_name="Monto total a pagar ($)")
    pago_semanal = models.DecimalField(max_digits=10, decimal_places=2, editable=False, verbose_name="Pago semanal ($)")
    saldo_pendiente = models.DecimalField(max_digits=10, decimal_places=2, editable=False, verbose_name="Saldo pendiente ($)")

    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default='PENDIENTE',
        verbose_name="Estado del préstamo"
    )
    motivo_rechazo = models.TextField(
        blank=True,
        null=True,
        help_text="Si rechazas la solicitud, escribe aquí la razón para que el cliente la vea en su portal.",
        verbose_name="Motivo de rechazo (opcional)"
    )
    fecha_solicitud = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de solicitud")
    fecha_aprobacion = models.DateTimeField(null=True, blank=True, verbose_name="Fecha de aprobación")

    class Meta:
        verbose_name = "Préstamo"
        verbose_name_plural = "Préstamos"
        ordering = ['-fecha_solicitud']

    def clean(self):
        # Regla de negocio: un solo préstamo activo o pendiente por cliente
        if self.estado in ['PENDIENTE', 'ACTIVO'] and self.cliente_id:
            existe_otro = Prestamo.objects.filter(
                cliente=self.cliente,
                estado__in=['PENDIENTE', 'ACTIVO']
            ).exclude(pk=self.pk).exists()
            if existe_otro:
                raise ValidationError(
                    "Este cliente ya tiene un préstamo Pendiente o Activo. Debe liquidarlo antes de solicitar otro."
                )

    def save(self, *args, **kwargs):
        # Al crear el préstamo por primera vez, congela la tasa y calcula montos
        if not self.pk:
            self.semanas_pactadas = self.plan.semanas
            self.tasa_aplicada = self.plan.tasa_interes
            interes = self.monto_solicitado * (self.tasa_aplicada / Decimal('100'))
            self.monto_total = round(self.monto_solicitado + interes, 2)
            self.pago_semanal = round(self.monto_total / Decimal(self.semanas_pactadas), 2)
            self.saldo_pendiente = self.monto_total
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Préstamo #{self.id} | {self.cliente} | ${self.monto_solicitado} ({self.get_estado_display()})"


class Pago(models.Model):
    """Abonos semanales realizados a un préstamo activo."""
    prestamo = models.ForeignKey(
        Prestamo,
        on_delete=models.CASCADE,
        related_name='pagos',
        verbose_name="Préstamo"
    )
    monto_abonado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Monto abonado ($)"
    )
    numero_semana = models.PositiveIntegerField(verbose_name="Número de semana pagada")
    fecha_pago = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de registro")
    referencia = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Folio / Comprobante"
    )

    class Meta:
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        ordering = ['numero_semana']

    def clean(self):
        if self.prestamo_id and self.prestamo.estado != 'ACTIVO':
            raise ValidationError("Solo se pueden registrar pagos en préstamos con estado ACTIVO.")
        if self.prestamo_id and self.monto_abonado and self.monto_abonado > self.prestamo.saldo_pendiente:
            raise ValidationError(
                f"El abono (${self.monto_abonado}) no puede superar el saldo pendiente (${self.prestamo.saldo_pendiente})."
            )

    def save(self, *args, **kwargs):
        es_nuevo = self.pk is None
        super().save(*args, **kwargs)
        # Actualiza el saldo del préstamo automáticamente al registrar un nuevo pago
        if es_nuevo:
            self.prestamo.saldo_pendiente = max(
                Decimal('0.00'),
                self.prestamo.saldo_pendiente - self.monto_abonado
            )
            if self.prestamo.saldo_pendiente == Decimal('0.00'):
                self.prestamo.estado = 'LIQUIDADO'
            self.prestamo.save()

    def __str__(self):
        return f"Pago Sem. {self.numero_semana} (${self.monto_abonado}) - Préstamo #{self.prestamo.id}"