from rest_framework import serializers
from .models import DotykackaProduct, DotykackaCategory
from accounts.models import User

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = '__all__'

class DotykackaProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = DotykackaProduct
        fields = '__all__'
        
class DotykackaCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = DotykackaCategory
        fields = '__all__'
