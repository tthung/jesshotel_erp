from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from django.contrib.auth import authenticate, get_user_model
from accounts.models import User
from nem.serializers import UserSerializer

User = get_user_model()

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        login_input = attrs.get("username")
        password = attrs.get("password")

        user = User.objects.filter(email=login_input).first() or \
               User.objects.filter(username=login_input).first()

        if user and user.is_active:
            auth_user = authenticate(username=user.username, password=password)
            if auth_user:
                return super().validate({"username": user.username, "password": password})

        raise serializers.ValidationError("No active account found with the given credentials")

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class UserView(APIView):
    def get(self, request):
        users = User.objects.filter(is_active=True)
        
        paginator = PageNumberPagination()
        paginator_users = paginator.paginate_queryset(users, request)
        serializer = UserSerializer(paginator_users, many=True)
        return paginator.get_paginated_response(serializer.data)

class MeView(APIView):
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)