
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    RegisterView, ProductViewSet, CartViewSet,
    OrderViewSet, CustomerCreateView, CustomerListView,
    ChangePasswordView, PasswordResetRequestView, PasswordResetConfirmView
)
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='products')
router.register(r'cart', CartViewSet, basename='cart')
router.register(r'orders', OrderViewSet, basename='orders')

urlpatterns = [
    path('', include(router.urls)),
    path('register/', RegisterView.as_view(), name='api-register'),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),   # login (username/password -> access+refresh)
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('customers/create/', CustomerCreateView.as_view(), name='customer-create'),
    path('customers/', CustomerListView.as_view(), name='customer-list'),
    path('change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('password-reset/', PasswordResetRequestView.as_view(), name='password-reset'),
    path('password-reset-confirm/<uidb64>/<token>/', PasswordResetConfirmView.as_view(), name='password-reset-confirm'),
]
