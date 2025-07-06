from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import CustomUser, TraderProfile


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT token serializer with user role information
    """
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        
        # Add custom claims
        token['role'] = user.role
        token['is_verified'] = user.is_verified
        token['username'] = user.username
        token['email'] = user.email
        
        return token
    
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add user information to response
        data.update({
            'user': {
                'id': self.user.id,
                'username': self.user.username,
                'email': self.user.email,
                'role': self.user.role,
                'is_verified': self.user.is_verified,
                'first_name': self.user.first_name,
                'last_name': self.user.last_name,
            }
        })
        
        return data


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for customer registration
    """
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'password', 'password_confirm', 'first_name', 'last_name')
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match.")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        user = CustomUser.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            role='customer'
        )
        return user


class TraderRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer for trader registration with company information
    """
    user = UserRegistrationSerializer()
    
    class Meta:
        model = TraderProfile
        fields = ('user', 'company_name', 'company_registration_number', 
                 'phone_number', 'address', 'company_document')
    
    def create(self, validated_data):
        user_data = validated_data.pop('user')
        
        # Create user with trader role
        user_serializer = UserRegistrationSerializer(data=user_data)
        user_serializer.is_valid(raise_exception=True)
        user = user_serializer.save()
        user.role = 'trader'
        user.save()
        
        # Create trader profile
        trader_profile = TraderProfile.objects.create(
            user=user,
            **validated_data
        )
        
        return trader_profile


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for user profile information
    """
    trader_profile = serializers.SerializerMethodField()
    
    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 
                 'role', 'is_verified', 'date_joined', 'trader_profile')
        read_only_fields = ('id', 'username', 'role', 'is_verified', 'date_joined')
    
    def get_trader_profile(self, obj):
        if obj.role == 'trader' and hasattr(obj, 'trader_profile'):
            return TraderProfileSerializer(obj.trader_profile).data
        return None


class TraderProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for trader profile information
    """
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_name = serializers.CharField(source='user.get_full_name', read_only=True)
    
    class Meta:
        model = TraderProfile
        fields = ('id', 'company_name', 'company_registration_number', 
                 'phone_number', 'address', 'company_document',
                 'verification_status', 'verification_notes', 
                 'verified_at', 'created_at', 'user_email', 'user_name')
        read_only_fields = ('id', 'verification_status', 'verification_notes', 
                           'verified_at', 'created_at', 'user_email', 'user_name')


class PasswordResetRequestSerializer(serializers.Serializer):
    """
    Serializer for password reset request
    """
    email = serializers.EmailField()
    
    def validate_email(self, value):
        if not CustomUser.objects.filter(email=value).exists():
            raise serializers.ValidationError("No user found with this email address.")
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Serializer for password reset confirmation
    """
    new_password = serializers.CharField(validators=[validate_password])
    new_password_confirm = serializers.CharField()
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("Passwords don't match.")
        return attrs
