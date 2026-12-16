from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User


class PlanPlazo(models.Model):
    """Planes de plazo e interés configurables por el administrador."""
    semanas = models.PositiveIntegerField(unique=True, verbose_name="Plazo en semanas")
    tasa_interes = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name="Tasa de interés (%)"
    )
    activo = models.BooleanField(default=True, verbose_name="Plan activo")

    class Meta:
        verbose_name = "Plan de Plazo"
        verbose_name_plural = "Planes de Plazo"
        ordering = ['semanas']

    def __str__(self):
        return f"{self.semanas} semanas ({self.tasa_interes}% interés)"


class Cliente(models.Model):
    """Perfil extendido vinculado al usuario de Django."""
    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='cliente',
        verbose_name="Usuario"
    )
    telefono = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Teléfono de contacto"
    )
    fecha_registro = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de registro"
    )

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        nombre = self.usuario.get_full_name() or self.usuario.username
        return f"{nombre} ({self.usuario.email})"


class Prestamo(models.Model):
    """Solicitudes y créditos activos de los clientes."""
    ESTADOS = [
        ('PENDIENTE', 'Pendiente'),
        ('ACTIVO', 'Activo'),
        ('LIQUIDADO', 'Liquidado'),
        ('RECHAZADO', 'Rechazado'),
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
        related_name='prestamos',
        verbose_name="Plazo y tasa elegidos"
    )
    monto_solicitado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Monto solicitado ($)"
    )
    tasa_aplicada = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        editable=False,
        default=Decimal('0.00'),
        verbose_name="Tasa aplicada (%)"
    )
    semanas_pactadas = models.PositiveIntegerField(
        editable=False,
        default=0,
        verbose_name="Semanas pactadas"
    )
    monto_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False,
        default=Decimal('0.00'),
        verbose_name="Total a pagar ($)"
    )
    pago_semanal = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        editable=False,
        default=Decimal('0.00'),
        verbose_name="Pago semanal ($)"
    )
    saldo_pendiente = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Saldo pendiente ($)"
    )
    motivo = models.TextField(verbose_name="Motivo del préstamo")
    archivo_ine = models.FileField(
        upload_to='documentos_ine/',
        verbose_name="Identificación oficial (INE)"
    )
    direccion = models.TextField(verbose_name="Dirección completa")
    estado = models.CharField(
        max_length=15,
        choices=ESTADOS,
        default='PENDIENTE',
        verbose_name="Estado del préstamo"
    )
    motivo_rechazo = models.TextField(
        blank=True,
        verbose_name="Motivo de rechazo / Observaciones"
    )
    fecha_solicitud = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de solicitud"
    )
    fecha_aprobacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha de aprobación"
    )

    class Meta:
        verbose_name = "Préstamo"
        verbose_name_plural = "Préstamos"
        ordering = ['-fecha_solicitud']

    def save(self, *args, **kwargs):
        self.tasa_aplicada = self.plan.tasa_interes
        self.semanas_pactadas = self.plan.semanas

        interes = self.monto_solicitado * (self.tasa_aplicada / Decimal('100'))
        self.monto_total = (self.monto_solicitado + interes).quantize(Decimal('0.01'))
        self.pago_semanal = (self.monto_total / Decimal(self.semanas_pactadas)).quantize(Decimal('0.01'))

        if not self.pk:
            self.saldo_pendiente = self.monto_total
        else:
            total_abonado = sum((p.monto_abonado for p in self.pagos.all()), Decimal('0.00'))
            self.saldo_pendiente = max(self.monto_total - total_abonado, Decimal('0.00'))
            if self.saldo_pendiente == Decimal('0.00') and self.estado == 'ACTIVO':
                self.estado = 'LIQUIDADO'

        super().save(*args, **kwargs)

    def __str__(self):
        nombre = self.cliente.usuario.get_full_name() or self.cliente.usuario.username
        return f"Préstamo #{self.id} | {nombre} | ${self.monto_solicitado} ({self.get_estado_display()})"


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
    numero_semana = models.PositiveIntegerField(verbose_name="Número de semana")
    fecha_pago = models.DateTimeField(auto_now_add=True, verbose_name="Fecha y hora de pago")
    referencia = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Folio / Comprobante"
    )

    class Meta:
        verbose_name = "Pago"
        verbose_name_plural = "Pagos"
        ordering = ['numero_semana']

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        total_abonado = sum((p.monto_abonado for p in self.prestamo.pagos.all()), Decimal('0.00'))
        self.prestamo.saldo_pendiente = max(self.prestamo.monto_total - total_abonado, Decimal('0.00'))
        if self.prestamo.saldo_pendiente == Decimal('0.00'):
            self.prestamo.estado = 'LIQUIDADO'
        self.prestamo.save(update_fields=['saldo_pendiente', 'estado'])

    def delete(self, *args, **kwargs):
        prestamo = self.prestamo
        super().delete(*args, **kwargs)
        total_abonado = sum((p.monto_abonado for p in prestamo.pagos.all()), Decimal('0.00'))
        prestamo.saldo_pendiente = max(prestamo.monto_total - total_abonado, Decimal('0.00'))
        prestamo.save(update_fields=['saldo_pendiente'])

    def __str__(self):
        return f"Pago Sem. {self.numero_semana} (${self.monto_abonado}) - {self.prestamo}"