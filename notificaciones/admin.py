from django.contrib import admin
from .models import EventoRecibido, Notificacion

@admin.register(EventoRecibido)
class EventoRecibidoAdmin(admin.ModelAdmin):
    list_display = ["evento_id", "tipo", "ciudadano_id", "procesado", "recibido"]
    list_filter = ["procesado", "tipo"]
    search_fields = ["evento_id", "ciudadano_id"]

@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ["evento_id", "canal", "destinatario", "estado", "intentos", "creada"]
    list_filter = ["canal", "estado"]
    search_fields = ["evento_id", "destinatario"]