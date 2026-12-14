from django.db.models.signals import pre_save
from django.dispatch import receiver
from django.conf import settings
from .models import Prestamo


def formatear_telefono_mx(telefono):
    # Limpia espacios, guiones o paréntesis y asegura formato internacional +52
    solo_digitos = ''.join(filter(str.isdigit, str(telefono)))
    if len(solo_digitos) == 10:
        return f"+52{solo_digitos}"
    if solo_digitos.startswith('52') and len(solo_digitos) == 12:
        return f"+{solo_digitos}"
    return f"+{solo_digitos}"


@receiver(pre_save, sender=Prestamo)
def notificar_aprobacion_sms(sender, instance, **kwargs):
    if not instance.pk:
        return

    try:
        prestamo_anterior = Prestamo.objects.get(pk=instance.pk)
    except Prestamo.DoesNotExist:
        return

    # Detecta el cambio exacto de PENDIENTE a ACTIVO
    if prestamo_anterior.estado == 'PENDIENTE' and instance.estado == 'ACTIVO':
        cliente = instance.cliente
        if not cliente.telefono:
            return

        telefono_destino = formatear_telefono_mx(cliente.telefono)
        nombre = cliente.usuario.first_name or cliente.usuario.username
        mensaje_sms = (
            f"CrediWeb: ¡Hola {nombre}! Tu prestamo #{instance.id} por "
            f"${instance.monto_solicitado} fue APROBADO. Tu pago semanal es de "
            f"${instance.pago_semanal} ({instance.semanas_pactadas} sem). "
            f"Revisa tu panel en http://localhost:8000/mi-cuenta/"
        )

        if getattr(settings, 'SMS_ENVIAR_REAL', False):
            from twilio.rest import Client
            client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
            client.messages.create(
                body=mensaje_sms,
                from_=settings.TWILIO_PHONE_NUMBER,
                to=telefono_destino
            )
        else:
            # Simulación en consola para pruebas locales sin costo
            print("\n" + "=" * 55)
            print(f"📱 [SMS SIMULADO] Para: {telefono_destino}")
            print(f"Mensaje: {mensaje_sms}")
            print("=" * 55 + "\n")