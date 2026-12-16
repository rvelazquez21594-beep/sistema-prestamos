from decimal import Decimal
from django.db.models import Sum
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Pago


@receiver([post_save, post_delete], sender=Pago)
def actualizar_saldo_y_liquidar(sender, instance, **kwargs):
    prestamo = instance.prestamo

    total_abonado = (
        Pago.objects.filter(prestamo=prestamo).aggregate(total=Sum('monto_abonado'))['total']
        or Decimal('0.00')
    )

    nuevo_saldo = prestamo.monto_total - total_abonado

    if nuevo_saldo <= Decimal('0.00'):
        prestamo.saldo_pendiente = Decimal('0.00')
        prestamo.estado = 'LIQUIDADO'
    else:
        prestamo.saldo_pendiente = nuevo_saldo
        if prestamo.estado == 'LIQUIDADO':
            prestamo.estado = 'ACTIVO'

    prestamo.save(update_fields=['saldo_pendiente', 'estado'])