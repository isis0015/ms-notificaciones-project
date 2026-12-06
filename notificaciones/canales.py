"""
Adaptadores de canal de notificación.

Cada función recibe una instancia de Notificacion y la envía.
Con NOTIF_PROVEEDOR_FAKE=1 solo imprime en consola (modo desarrollo).
Con NOTIF_PROVEEDOR_FAKE=0 llama a Twilio / Brevo de verdad.
"""
import logging

from django.conf import settings

logger = logging.getLogger(__name__)


def enviar_whatsapp(notif) -> None:
    """Envía notif.cuerpo vía WhatsApp al notif.destinatario."""
    if getattr(settings, "NOTIF_PROVEEDOR_FAKE", True):
        logger.info(
            "[FAKE-WA] Para: %s | Cuerpo: %s", notif.destinatario, notif.cuerpo
        )
        return

    from twilio.rest import Client  # noqa: PLC0415

    client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    content_sid = settings.TWILIO_CONTENT_SIDS.get(notif.evento_id.split(":")[0])

    if content_sid:
        client.messages.create(
            from_=settings.TWILIO_WHATSAPP_FROM,
            to=notif.destinatario,
            content_sid=content_sid,
        )
    else:
        client.messages.create(
            from_=settings.TWILIO_WHATSAPP_FROM,
            to=notif.destinatario,
            body=notif.cuerpo,
        )


def enviar_correo(notif) -> None:
    """Envía notif.cuerpo por correo a notif.destinatario con Brevo."""
    if getattr(settings, "NOTIF_PROVEEDOR_FAKE", True):
        logger.info(
            "[FAKE-EMAIL] Para: %s | Asunto: %s | Cuerpo: %s",
            notif.destinatario,
            notif.asunto,
            notif.cuerpo,
        )
        return

    import sib_api_v3_sdk  # noqa: PLC0415
    from sib_api_v3_sdk.rest import ApiException  # noqa: PLC0415

    cfg = sib_api_v3_sdk.Configuration()
    cfg.api_key["api-key"] = settings.BREVO_API_KEY
    api = sib_api_v3_sdk.TransactionalEmailsApi(sib_api_v3_sdk.ApiClient(cfg))

    email = sib_api_v3_sdk.SendSmtpEmail(
        sender={"name": settings.EMAIL_REMITENTE_NOMBRE, "email": settings.EMAIL_REMITENTE},
        to=[{"email": notif.destinatario}],
        subject=notif.asunto,
        text_content=notif.cuerpo,
    )
    try:
        api.send_transac_email(email)
    except ApiException as exc:
        raise RuntimeError(f"Brevo error {exc.status}: {exc.body}") from exc


DESPACHADOR = {
    "whatsapp": enviar_whatsapp,
    "correo": enviar_correo,
}
