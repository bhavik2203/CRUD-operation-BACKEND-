from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenBlacklistView, TokenRefreshView
from licenses.auth import LoginView, RegisterView
from licenses.master import DepartmentViewSet, EmployeeViewSet, SoftwareViewSet
from licenses.views import LicenseViewSet

router = DefaultRouter()
router.register('licenses', LicenseViewSet)
router.register('departments', DepartmentViewSet)
router.register('employees', EmployeeViewSet)
router.register('software', SoftwareViewSet)

urlpatterns = [
    path('api/', include(router.urls)),
    path('api/auth/register/', RegisterView.as_view()),
    path('api/auth/login/', LoginView.as_view()),
    path('api/auth/refresh/', TokenRefreshView.as_view()),
    path('api/auth/logout/', TokenBlacklistView.as_view()),
]