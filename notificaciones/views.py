import logging

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import mixins, status, viewsets
from rest_framework.authentication import BasicAuthentication, SessionAuthentication
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from notificaciones.models import EventoRecibido, Notificacion
from notificaciones.permissions import EsServicioInterno
from notificaciones.serializers import EventoEntradaSerializer, EventoRecibidoSerializer, NotificacionSerializer
from notificaciones.tasks import procesar_evento          # <- Paso 6


logger = logging.getLogger(__name__)

# Esta vista solo sabe hacer POST (crear). No sabe listar, no sabe borrar, no sabe actualizer
# viewsets -> Es la base para hacer un API con DRF
class EventoViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    """
    POST /api/eventos/
    Header obligatorio: X-Servicio-Token: <token>
    """

    queryset = EventoRecibido.objects.all()
    serializer_class = EventoEntradaSerializer
    authentication_classes = [SessionAuthentication, BasicAuthentication] # Autenticar
    permission_classes = [EsServicioInterno] # Autorizamos

    def create(self, request, *args, **kwargs):
        entrada = EventoEntradaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        d = entrada.validated_data

        evento, creado = EventoRecibido.objects.get_or_create( # Idempotencia
            evento_id=d["evento_id"],
            defaults={
                "tipo": d["tipo"],
                "ciudadano_id": d["ciudadano_id"],
                "payload": d["payload"],
            },
        )

        if creado:
            # Paso 6: aquí se encola el procesamiento en Celery
            try:
                procesar_evento.delay(str(evento.pk))
            except Exception:
                # Si el broker no está disponible el evento queda pendiente;
                # reencolar_eventos lo recogerá en el siguiente tick de Beat.
                logger.warning(
                    "No se pudo encolar procesar_evento(%s); se reintentará vía Beat",
                    evento.pk,
                )
            return Response(
                EventoRecibidoSerializer(evento).data,
                status=status.HTTP_201_CREATED,
            )

        return Response(
            {"detalle": "evento ya recibido", "id": str(evento.pk)},
            status=status.HTTP_200_OK,
        )

class NotificacionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET /api/notificaciones/          — listado paginado
    GET /api/notificaciones/{id}/     — detalle
    Filtros: ?evento_id=&canal=&estado=
    """

    queryset = Notificacion.objects.all().order_by("-creada")
    serializer_class = NotificacionSerializer
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["evento_id", "canal", "estado"]
