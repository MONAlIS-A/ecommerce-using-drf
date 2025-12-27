from rest_framework import generics, viewsets, status, permissions
from rest_framework.response import Response
from rest_framework.decorators import action, api_view, permission_classes
from django.contrib.auth.models import User
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken

from django.contrib.auth import authenticate
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes

from django.core.mail import send_mail
from django.conf import settings

from .models import Product, Cart, OrderPlaced, Customer
from .serializers import (
    ProductSerializer, CartSerializer, CartCreateSerializer,
    OrderPlacedSerializer, RegisterSerializer, CustomerSerializer, UserSerializer
)

# Registration
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]



# Product viewset (list/retrieve)
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all().order_by('-id')
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]

# Cart viewset
class CartViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CartSerializer

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action in ['create','update','partial_update']:
            return CartCreateSerializer
        return CartSerializer

    def perform_create(self, serializer):
        product = serializer.validated_data['product']
        quantity = serializer.validated_data.get('quantity', 1)
        cart_item, created = Cart.objects.get_or_create(user=self.request.user, product=product)
        if not created:
            cart_item.quantity += quantity
            cart_item.save()
        else:
            cart_item.quantity = quantity
            cart_item.save()
        return

    @action(detail=True, methods=['post'])
    def increment(self, request, pk=None):
        cart_item = self.get_object()
        cart_item.quantity += 1
        cart_item.save()
        return Response(CartSerializer(cart_item, context={'request': request}).data)

    @action(detail=True, methods=['post'])
    def decrement(self, request, pk=None):
        cart_item = self.get_object()
        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save()
            return Response(CartSerializer(cart_item, context={'request': request}).data)
        else:
            cart_item.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

# Orders
class OrderViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = OrderPlacedSerializer

    def get_queryset(self):
        return OrderPlaced.objects.filter(user=self.request.user).order_by('-ordered_date')

    def create(self, request, *args, **kwargs):
        cust_id = request.data.get('customer_id')
        try:
            customer = Customer.objects.get(id=cust_id, user=request.user)
        except Customer.DoesNotExist:
            return Response({"detail":"Customer not found."}, status=status.HTTP_400_BAD_REQUEST)

        cart_items = Cart.objects.filter(user=request.user)
        if not cart_items.exists():
            return Response({"detail":"Cart is empty."}, status=status.HTTP_400_BAD_REQUEST)

        created_orders = []
        for c in cart_items:
            order = OrderPlaced.objects.create(
                user=request.user,
                customer=customer,
                product=c.product,
                quantity=c.quantity
            )
            created_orders.append(order)
            c.delete()

        serializer = OrderPlacedSerializer(created_orders, many=True)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

# Profile (customer) endpoints
class CustomerCreateView(generics.CreateAPIView):
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class CustomerListView(generics.ListAPIView):
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAuthenticated]
    def get_queryset(self):
        return Customer.objects.filter(user=self.request.user)

# Password change for logged-in user
from rest_framework.views import APIView

class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    def post(self, request):
        user = request.user
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        if not user.check_password(old_password):
            return Response({"old_password": ["Wrong password."]}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user.set_password(new_password)
            user.save()
            return Response({"detail":"Password changed successfully."})
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

# Forgot password: request reset (send email with uid and token)
class PasswordResetRequestView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request):
        email = request.data.get('email')
        if not email:
            return Response({"email":"Required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return Response({"detail":"If the email exists, a reset link will be sent."})
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        reset_link = f"{request.scheme}://{request.get_host()}/api/password-reset-confirm/{uid}/{token}/"
        subject = "Password reset requested"
        message = f"Use this link to reset your password: {reset_link}"
        send_mail(subject, message, settings.EMAIL_HOST_USER, [email], fail_silently=False)
        return Response({"detail":"Password reset link sent (if email exists)."})


# Password reset confirm
class PasswordResetConfirmView(APIView):
    permission_classes = [permissions.AllowAny]
    def post(self, request, uidb64, token):
        try:
            uid = urlsafe_base64_decode(uidb64).decode()
            user = User.objects.get(pk=uid)
        except Exception:
            return Response({"detail":"Invalid link."}, status=status.HTTP_400_BAD_REQUEST)
        if not default_token_generator.check_token(user, token):
            return Response({"detail":"Token invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)
        new_password = request.data.get('new_password')
        if not new_password:
            return Response({"new_password": "required"}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(new_password)
        user.save()
        return Response({"detail":"Password has been reset."})
