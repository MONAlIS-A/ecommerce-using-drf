from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from .models import Customer, Product, Cart, OrderPlaced

# User serializer (read)
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id','username','email','first_name','last_name']

# Registration serializer
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2')

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return data

    def create(self, validated_data):
        username = validated_data['username']
        email = validated_data.get('email', '')
        password = validated_data['password']
        user = User.objects.create_user(username=username, email=email)
        user.set_password(password)
        user.save()
        return user

# Customer profile serializer
class CustomerSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    class Meta:
        model = Customer
        fields = ['id','user','name','division','district','thana','villorroad','zipcode']

# Product serializer
class ProductSerializer(serializers.ModelSerializer):
    product_image = serializers.ImageField(read_only=True)
    class Meta:
        model = Product
        fields = ['id','title','selling_price','discounted_price','description','brand','category','product_image']

# Cart serializer
class CartSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    product_id = serializers.PrimaryKeyRelatedField(write_only=True, source='product', queryset=Product.objects.all())
    user = serializers.PrimaryKeyRelatedField(read_only=True, default=serializers.CurrentUserDefault())

    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ['id','user','product','product_id','quantity','total_cost']

    def get_total_cost(self, obj):
        return obj.total_cost

# Create / update Cart (for adding)
class CartCreateSerializer(serializers.ModelSerializer):
    product_id = serializers.PrimaryKeyRelatedField(write_only=True, source='product', queryset=Product.objects.all())
    class Meta:
        model = Cart
        fields = ['id','product_id','quantity']

# OrderPlaced serializer
class OrderPlacedSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    customer = CustomerSerializer(read_only=True)
    class Meta:
        model = OrderPlaced
        fields = ['id','user','customer','product','quantity','ordered_date','status','total_cost']
