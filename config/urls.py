from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenBlacklistView, TokenRefreshView
from licenses.auth import LoginView, RegisterView
from licenses.master import DepartmentViewSet, EmployeeViewSet, SoftwareViewSet
from licenses.users import UserViewSet
from licenses.views import ApproveRole, Dashboard, LicenseViewSet

router = DefaultRouter()
router.register('licenses', LicenseViewSet)
router.register('departments', DepartmentViewSet)
router.register('employees', EmployeeViewSet)
router.register('software', SoftwareViewSet)
router.register('users', UserViewSet, basename='users')

urlpatterns = [
    path('api/', include(router.urls)),
    path('api/dashboard/', Dashboard.as_view()),
    path('api/role-requests/', ApproveRole.as_view()),
    path('api/role-requests/<int:pk>/', ApproveRole.as_view()),
    path('api/auth/register/', RegisterView.as_view()),
    path('api/auth/login/', LoginView.as_view()),
    path('api/auth/refresh/', TokenRefreshView.as_view()),
    path('api/auth/logout/', TokenBlacklistView.as_view()),
]