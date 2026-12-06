from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from notificaciones.views import EventoViewSet, NotificacionViewSet

router = DefaultRouter()
router.register("eventos", EventoViewSet, basename="evento")
router.register("notificaciones", NotificacionViewSet, basename="notificacion")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
]
