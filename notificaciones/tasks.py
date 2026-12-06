import logging
from datetime import datetime, timezone

from celery import shared_task
from django.db import IntegrityError

from .canales import DESPACHADOR            # <- Paso 8
from .clients import obtener_contacto
from .models import EventoRecibido, Notificacion

logger = logging.getLogger(__name__)


def _cuerpo_whatsapp(evento: EventoRecibido) -> str:
    p = evento.payload
    if evento.tipo == "infraccion.creada":
        return (
            f"Tienes una infracción ({p.get('folio', '')}) "
            f"por ${p.get('monto', '?')}. "
            "Consulta y paga en el portal municipal."
        )
    return f"Notificación: {evento.tipo}"


def _cuerpo_correo(evento: EventoRecibido) -> tuple[str, str]:
    p = evento.payload
    if evento.tipo == "infraccion.creada":
        asunto = f"Infracción {p.get('folio', '')} registrada"
        cuerpo = (
            f"Se registró la infracción {p.get('folio', '')} "
            f"por un monto de ${p.get('monto', '?')}.\n"
            "Ingresa al portal para más información."
        )
        return asunto, cuerpo
    return evento.tipo, f"Evento: {evento.tipo}"


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def procesar_evento(self, evento_pk: str) -> None:
    """Crea una Notificacion por canal y encola enviar_notificacion."""
    try:
        evento = EventoRecibido.objects.get(pk=evento_pk)
    except EventoRecibido.DoesNotExist:
        logger.error("EventoRecibido %s no existe", evento_pk)
        return

    if evento.procesado:
        return

    contacto = obtener_contacto(evento.ciudadano_id)
    if not contacto:
        logger.warning("Sin contacto para ciudadano %s, reintentando", evento.ciudadano_id)
        raise self.retry(exc=RuntimeError("sin contacto"))

    creadas = []

    telefono = contacto.get("telefono")
    if telefono:
        try:
            notif, _ = Notificacion.objects.get_or_create(
                evento_id=evento.evento_id,
                canal=Notificacion.Canal.WHATSAPP,
                defaults={
                    "destinatario": telefono,
                    "cuerpo": _cuerpo_whatsapp(evento),
                },
            )
            creadas.append(notif)
        except IntegrityError:
            pass

    email = contacto.get("email")
    if email:
        asunto, cuerpo = _cuerpo_correo(evento)
        try:
            notif, _ = Notificacion.objects.get_or_create(
                evento_id=evento.evento_id,
                canal=Notificacion.Canal.CORREO,
                defaults={"destinatario": email, "asunto": asunto, "cuerpo": cuerpo},
            )
            creadas.append(notif)
        except IntegrityError:
            pass

    for notif in creadas:                     # <- Paso 8
        enviar_notificacion.delay(str(notif.pk))

    evento.procesado = True
    evento.procesado_en = datetime.now(tz=timezone.utc)
    evento.save(update_fields=["procesado", "procesado_en"])

@shared_task(bind=True, max_retries=5, default_retry_delay=120)
def enviar_notificacion(self, notif_pk: str) -> None:
    """Envía una Notificacion por su canal con reintentos exponenciales."""
    try:
        notif = Notificacion.objects.get(pk=notif_pk)
    except Notificacion.DoesNotExist:
        logger.error("Notificacion %s no existe", notif_pk)
        return

    if notif.estado == Notificacion.Estado.ENVIADA:
        return

    notif.intentos += 1
    fn = DESPACHADOR.get(notif.canal)
    if fn is None:
        notif.estado = Notificacion.Estado.FALLIDA
        notif.error = f"Canal desconocido: {notif.canal}"
        notif.save(update_fields=["intentos", "estado", "error"])
        return

    try:
        fn(notif)
        notif.estado = Notificacion.Estado.ENVIADA
        notif.enviada_en = datetime.now(tz=timezone.utc)
        notif.error = ""
        notif.save(update_fields=["intentos", "estado", "enviada_en", "error"])
    except Exception as exc:
        notif.error = str(exc)
        notif.save(update_fields=["intentos", "error"])
        countdown = 2 ** self.request.retries * 60
        raise self.retry(exc=exc, countdown=countdown)

@shared_task
def reencolar_eventos() -> None:
    """Celery Beat: encola EventoRecibido que aún no se han procesado."""
    no_procesados = EventoRecibido.objects.filter(procesado=False)
    total = 0
    for ev in no_procesados.iterator():
        procesar_evento.delay(str(ev.pk))
        total += 1
    if total:
        logger.info("reencolar_eventos: %d eventos reencolados", total)


@shared_task
def reencolar_pendientes() -> None:
    """Celery Beat: reencola notificaciones pendientes o fallidas con < 5 intentos."""
    pendientes = Notificacion.objects.filter(
        estado__in=[Notificacion.Estado.PENDIENTE, Notificacion.Estado.FALLIDA],
        intentos__lt=5,
    )
    total = 0
    for notif in pendientes.iterator():
        enviar_notificacion.delay(str(notif.pk))
        total += 1
    if total:
        logger.info("reencolar_pendientes: %d notificaciones reencoladas", total)
