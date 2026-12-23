from django.urls import include, path
from rest_framework.routers import DefaultRouter
from licenses.views import LicenseViewSet

router = DefaultRouter()
router.register('licenses', LicenseViewSet)

urlpatterns = [path('api/', include(router.urls))]