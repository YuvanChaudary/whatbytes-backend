"""URL routes for the doctors application."""

from rest_framework.routers import DefaultRouter

from .views import DoctorViewSet

router = DefaultRouter()
router.register("", DoctorViewSet, basename="doctor")

urlpatterns = router.urls
