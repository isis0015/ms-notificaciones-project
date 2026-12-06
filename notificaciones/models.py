from django.db import models

class EventoRecibido(models.Model):
    """Registro de cada evento que llega por POST /api/eventos/."""

    evento_id = models.CharField(max_length=60, unique=True, db_index=True)
    tipo = models.CharField(max_length=60)  # p.ej. "infraccion.creada"
    payload = models.JSONField(default=dict)
    ciudadano_id = models.CharField(max_length=24, db_index=True)
    recibido = models.DateTimeField(auto_now_add=True)
    procesado = models.BooleanField(default=False)
    procesado_en = models.DateTimeField(null=True, blank=True)


    class Meta:
        db_table = "eventos_recibidos"
        indexes = [
            models.Index(fields=["procesado", "recibido"]),
        ]

    def __str__(self):
        return f"{self.tipo}:{self.evento_id}"


class Notificacion(models.Model):
    """Una notificación por canal derivada de un EventoRecibido."""

    class Canal(models.TextChoices):
        WHATSAPP = "whatsapp", "WhatsApp"
        CORREO = "correo", "Correo"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        ENVIADA = "enviada", "Enviada"
        FALLIDA = "fallida", "Fallida"

    evento_id = models.CharField(max_length=60, db_index=True)
    canal = models.CharField(max_length=10, choices=Canal.choices)
    destinatario = models.CharField(max_length=255)  # número o e-mail
    asunto = models.CharField(max_length=255, blank=True)
    cuerpo = models.TextField()
    estado = models.CharField(
        max_length=10, choices=Estado.choices, default=Estado.PENDIENTE
    )
    intentos = models.PositiveSmallIntegerField(default=0)
    enviada_en = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)
    creada = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notificaciones"
        # Un evento genera exactamente una notificación por canal
        unique_together = [("evento_id", "canal")]
        indexes = [
            models.Index(fields=["estado", "creada"]),
        ]

    def __str__(self):
        return f"{self.canal}:{self.evento_id} ({self.estado})"