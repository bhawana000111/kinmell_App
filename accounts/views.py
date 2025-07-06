from rest_framework import status, generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model, authenticate, login, logout
from django.core.mail import send_mail
from django.conf import settings
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
from .models import CustomUser, TraderProfile
from .serializers import (
    CustomTokenObtainPairSerializer,
    UserRegistrationSerializer,
    TraderRegistrationSerializer,
    UserProfileSerializer,
    TraderProfileSerializer,
    PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer
)

User = get_user_model()


class CustomTokenObtainPairView(TokenObtainPairView):
    """
    Custom JWT token view with additional user information
    """
    serializer_class = CustomTokenObtainPairSerializer


class UserRegistrationView(generics.CreateAPIView):
    """
    Customer registration endpoint
    """
    queryset = CustomUser.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Generate tokens for immediate login
        refresh = RefreshToken.for_user(user)

        return Response({
            'message': 'Registration successful',
            'user': UserProfileSerializer(user).data,
            'tokens': {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }
        }, status=status.HTTP_201_CREATED)


class TraderRegistrationView(generics.CreateAPIView):
    """
    Trader registration endpoint with document upload
    """
    queryset = TraderProfile.objects.all()
    serializer_class = TraderRegistrationSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        trader_profile = serializer.save()

        return Response({
            'message': 'Trader registration successful. Your account is pending admin approval.',
            'trader_profile': TraderProfileSerializer(trader_profile).data
        }, status=status.HTTP_201_CREATED)


class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    User profile view for authenticated users
    """
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class TraderProfileView(generics.RetrieveUpdateAPIView):
    """
    Trader profile view for authenticated traders
    """
    serializer_class = TraderProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        if self.request.user.role != 'trader':
            raise permissions.PermissionDenied("Only traders can access this endpoint")

        try:
            return self.request.user.trader_profile
        except TraderProfile.DoesNotExist:
            raise permissions.PermissionDenied("Trader profile not found")


class LogoutView(APIView):
    """
    Logout view that blacklists the refresh token
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh_token"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({"message": "Successfully logged out"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": "Invalid token"}, status=status.HTTP_400_BAD_REQUEST)


class PasswordResetRequestView(generics.GenericAPIView):
    """
    Request password reset via email
    """
    serializer_class = PasswordResetRequestSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        user = User.objects.get(email=email)

        # Generate password reset token
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))

        # Create reset link (you'll need to implement the frontend route)
        reset_link = f"{request.build_absolute_uri('/')[:-1]}/reset-password/{uid}/{token}/"

        # Send email
        subject = 'Password Reset Request - Kinmel Ecommerce'
        message = f"""
        Hi {user.get_full_name() or user.username},

        You requested a password reset for your Kinmel Ecommerce account.

        Click the link below to reset your password:
        {reset_link}

        If you didn't request this, please ignore this email.

        Best regards,
        Kinmel Ecommerce Team
        """

        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
        )

        return Response({
            'message': 'Password reset email sent successfully'
        }, status=status.HTTP_200_OK)


class PasswordResetConfirmView(generics.GenericAPIView):
    """
    Confirm password reset with token
    """
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request, uidb64, token):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response({
                'error': 'Invalid reset link'
            }, status=status.HTTP_400_BAD_REQUEST)

        if not default_token_generator.check_token(user, token):
            return Response({
                'error': 'Invalid or expired reset link'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Set new password
        user.set_password(serializer.validated_data['new_password'])
        user.save()

        return Response({
            'message': 'Password reset successful'
        }, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_status(request):
    """
    Get current user status and role information
    """
    user = request.user
    data = {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role,
        'is_verified': user.is_verified,
        'is_active': user.is_active,
    }

    if user.role == 'trader' and hasattr(user, 'trader_profile'):
        data['trader_profile'] = {
            'company_name': user.trader_profile.company_name,
            'verification_status': user.trader_profile.verification_status,
            'verified_at': user.trader_profile.verified_at,
        }

    return Response(data)


# Frontend Views
def login_page(request):
    """
    Display login page
    """
    if request.user.is_authenticated:
        return redirect('/')
    return render(request, 'accounts/login.html')


def register_page(request):
    """
    Display registration page
    """
    if request.user.is_authenticated:
        return redirect('/')
    return render(request, 'accounts/register.html')


def trader_register_page(request):
    """
    Display trader registration page
    """
    if request.user.is_authenticated:
        return redirect('/')
    return render(request, 'accounts/trader_register.html')


@csrf_exempt
def frontend_login(request):
    """
    Handle frontend login form submission
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            username = data.get('username')
            password = data.get('password')

            if not username or not password:
                return JsonResponse({
                    'success': False,
                    'message': 'Username and password are required'
                }, status=400)

            user = authenticate(request, username=username, password=password)

            if user is not None:
                if user.is_active:
                    login(request, user)

                    # Generate JWT tokens
                    refresh = RefreshToken.for_user(user)

                    return JsonResponse({
                        'success': True,
                        'message': 'Login successful',
                        'user': {
                            'id': user.id,
                            'username': user.username,
                            'email': user.email,
                            'role': user.role,
                            'is_verified': user.is_verified
                        },
                        'tokens': {
                            'refresh': str(refresh),
                            'access': str(refresh.access_token),
                        }
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'message': 'Account is deactivated'
                    }, status=400)
            else:
                return JsonResponse({
                    'success': False,
                    'message': 'Invalid username or password'
                }, status=400)

        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': 'An error occurred during login'
            }, status=500)

    return JsonResponse({
        'success': False,
        'message': 'Method not allowed'
    }, status=405)


@csrf_exempt
def frontend_register(request):
    """
    Handle frontend customer registration form submission
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)

            # Validate required fields
            required_fields = ['username', 'email', 'password', 'first_name', 'last_name']
            for field in required_fields:
                if not data.get(field):
                    return JsonResponse({
                        'success': False,
                        'message': f'{field.replace("_", " ").title()} is required'
                    }, status=400)

            # Check if username already exists
            if User.objects.filter(username=data['username']).exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Username already exists'
                }, status=400)

            # Check if email already exists
            if User.objects.filter(email=data['email']).exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Email already exists'
                }, status=400)

            # Create user
            user = User.objects.create_user(
                username=data['username'],
                email=data['email'],
                password=data['password'],
                first_name=data['first_name'],
                last_name=data['last_name'],
                role='customer'
            )

            # Auto-login after registration
            login(request, user)

            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)

            return JsonResponse({
                'success': True,
                'message': 'Registration successful',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'role': user.role,
                    'first_name': user.first_name,
                    'last_name': user.last_name
                },
                'tokens': {
                    'refresh': str(refresh),
                    'access': str(refresh.access_token),
                }
            })

        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'message': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Registration failed: {str(e)}'
            }, status=500)

    return JsonResponse({
        'success': False,
        'message': 'Method not allowed'
    }, status=405)


@csrf_exempt
def frontend_trader_register(request):
    """
    Handle frontend trader registration form submission
    """
    if request.method == 'POST':
        try:
            # Handle multipart form data
            data = {
                'username': request.POST.get('username'),
                'email': request.POST.get('email'),
                'first_name': request.POST.get('first_name'),
                'last_name': request.POST.get('last_name'),
                'phone': request.POST.get('phone'),
                'company_name': request.POST.get('company_name'),
                'business_type': request.POST.get('business_type'),
                'business_address': request.POST.get('business_address'),
                'tax_id': request.POST.get('tax_id'),
            }

            # Validate required fields
            required_fields = ['username', 'email', 'first_name', 'last_name', 'phone',
                             'company_name', 'business_type', 'business_address', 'tax_id']
            for field in required_fields:
                if not data.get(field):
                    return JsonResponse({
                        'success': False,
                        'message': f'{field.replace("_", " ").title()} is required'
                    }, status=400)

            # Check if username already exists
            if User.objects.filter(username=data['username']).exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Username already exists'
                }, status=400)

            # Check if email already exists
            if User.objects.filter(email=data['email']).exists():
                return JsonResponse({
                    'success': False,
                    'message': 'Email already exists'
                }, status=400)

            # Generate random password for trader
            import secrets
            import string
            password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(12))

            # Create user (inactive until approved)
            user = User.objects.create_user(
                username=data['username'],
                email=data['email'],
                password=password,
                first_name=data['first_name'],
                last_name=data['last_name'],
                role='trader',
                is_active=False  # Inactive until admin approval
            )

            # Create trader profile
            from .models import TraderProfile
            trader_profile = TraderProfile.objects.create(
                user=user,
                phone=data['phone'],
                company_name=data['company_name'],
                business_type=data['business_type'],
                business_address=data['business_address'],
                tax_id=data['tax_id'],
                verification_status='pending'
            )

            # Handle file uploads
            files = ['business_license', 'tax_certificate', 'identity_document']
            for file_field in files:
                if file_field in request.FILES:
                    setattr(trader_profile, file_field, request.FILES[file_field])

            trader_profile.save()

            # TODO: Send email notification to admin and trader
            # For now, just return success

            return JsonResponse({
                'success': True,
                'message': 'Trader application submitted successfully! You will receive login credentials via email once approved.'
            })

        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'Registration failed: {str(e)}'
            }, status=500)

    return JsonResponse({
        'success': False,
        'message': 'Method not allowed'
    }, status=405)


def frontend_logout(request):
    """
    Handle frontend logout
    """
    logout(request)
    return redirect('/')
