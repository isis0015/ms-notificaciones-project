"""Cliente hacia svc-usuarios para obtener contacto del ciudadano."""
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

_CONTACTO_FAKE = {
    "telefono": "whatsapp:+523535367166",
    "email": "mcs_lmartinez@accitesz.com", #"leonardo.martinez.gonzalez.2026@gmail.com",
}


def obtener_contacto(ciudadano_id: str) -> dict:
    """Devuelve {"telefono": "whatsapp:+52...", "email": "..."}."""
    if getattr(settings, "USUARIOS_FAKE", True):
        return _CONTACTO_FAKE

    url = f"{settings.USUARIOS_URL}/api/usuarios/{ciudadano_id}/contacto/"
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        logger.error("No se pudo obtener contacto de %s: %s", ciudadano_id, exc)
        return {}
