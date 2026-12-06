from django_mongodb_extensions.rest_framework import MongoModelSerializer
from rest_framework import serializers

from notificaciones.models import EventoRecibido, Notificacion


class EventoEntradaSerializer(serializers.Serializer):
    """Validación del cuerpo de POST /api/eventos/."""

    evento_id = serializers.CharField(max_length=60)
    tipo = serializers.CharField(max_length=60)
    ciudadano_id = serializers.CharField(max_length=24)
    payload = serializers.DictField(default=dict)


class EventoRecibidoSerializer(MongoModelSerializer):
    class Meta:
        model = EventoRecibido
        fields = "__all__"


class NotificacionSerializer(MongoModelSerializer):
    class Meta:
        model = Notificacion
        fields = "__all__"
