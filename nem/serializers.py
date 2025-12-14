from rest_framework import serializers
from decimal import Decimal
from api.models import DotykackaProduct, DotykackaCategory, DotykackaTable
from nem.models import Guest, OrderItem, TableBill, Table, Location, Restaurant, Discount, PendingDiscount
from accounts.models import User

class UserSerializer(serializers.ModelSerializer):
    employee_picture = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'name', 'password', 'last_login', 'is_superuser', 'is_staff', 'is_manager', 'is_active', 'date_joined', 'last_updated', 'groups', 'user_permissions', 'employee_picture', 'location',]

    def get_employee_picture(self, obj):
        if hasattr(obj, 'employee') and obj.employee.picture:
            return obj.employee.picture
        return None

class DotykackaProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = DotykackaProduct
        fields = '__all__'
        
class DotykackaCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = DotykackaCategory
        fields = '__all__'
        
class DotykackaTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = DotykackaTable
        fields = '__all__'

class GuestSerializer(serializers.ModelSerializer):
    display_name = serializers.SerializerMethodField()
    class Meta:
        model = Guest
        fields = '__all__'

    def get_display_name(self, obj):
        return obj.display_name()

class OrderItemSerializer(serializers.ModelSerializer):
    product_name = serializers.SerializerMethodField()
    product = serializers.PrimaryKeyRelatedField(queryset=DotykackaProduct.objects.all())
    price_after_discount = serializers.SerializerMethodField()
    
    price_gross = serializers.DecimalField(max_digits=10, decimal_places=2)
    price_net = serializers.DecimalField(max_digits=10, decimal_places=2)
    vat = serializers.DecimalField(max_digits=10, decimal_places=2)

    def get_product_name(self, obj):
        return obj.product.name if obj.product else None

    def get_price_after_discount(self, obj):
        try:
            table = obj.table
            pending = PendingDiscount.objects.filter(table=table).last()
            if not pending:
                return float(obj.price_gross)

            if pending.apply_to == 'entire_table':
                pass
            elif pending.apply_to == 'self' and obj.guest != pending.applied_by:
                return float(obj.price_gross)
            elif pending.apply_to == 'selected' and obj.guest not in pending.selected_guests.all():
                return float(obj.price_gross)

            discount_percent = pending.discount.discount_value or 0
            discounted_price = float(obj.price_gross) * (1 - discount_percent / 100)
            return round(discounted_price, 2)
        except:
            return float(obj.price_gross)

    class Meta:
        model = OrderItem
        fields = '__all__'

class TableBillSerializer(serializers.ModelSerializer):
    class Meta:
        model = TableBill
        fields = '__all__'

class TableSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField()
    updated_by = serializers.StringRelatedField()
    dotykacka_table_name = serializers.CharField(source='dotykacka_table.name', read_only=True)
    
    class Meta:
        model = Table
        fields = '__all__'

class LocationSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField()
    updated_by = serializers.StringRelatedField()
    
    class Meta:
        model = Location
        fields = '__all__'

class RestaurantSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField()
    updated_by = serializers.StringRelatedField()
    class Meta:
        model = Restaurant
        fields = '__all__'
        
class DiscountSerializer(serializers.ModelSerializer):
    created_by = serializers.StringRelatedField(read_only=True)
    updated_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Discount
        fields = '__all__'