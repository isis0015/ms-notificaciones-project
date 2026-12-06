import hmac

from django.conf import settings
from rest_framework.permissions import BasePermission


class EsServicioInterno(BasePermission):
    """Valida el header X-Servicio-Token contra settings.SERVICIO_TOKEN."""

    message = "X-Servicio-Token inválido o ausente."

    def has_permission(self, request, view):
        token_esperado = getattr(settings, "SERVICIO_TOKEN", "")
        token_enviado = request.headers.get("X-Servicio-Token", "")
        if not token_esperado or not token_enviado:
            return False
        return hmac.compare_digest(token_esperado, token_enviado)