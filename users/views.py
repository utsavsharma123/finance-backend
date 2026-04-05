from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema, OpenApiExample
from .serializers import LoginSerializer, UserProfileSerializer, UpdateUserSerializer


class LoginView(APIView):
    """Login with username and password to receive JWT tokens."""
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Auth'],
        summary='Login',
        description='Authenticate with username and password. Returns access and refresh JWT tokens.',
        request=LoginSerializer,
        responses={
            200: {
                'type': 'object',
                'properties': {
                    'access': {'type': 'string', 'description': 'JWT access token (valid 24h)'},
                    'refresh': {'type': 'string', 'description': 'JWT refresh token (valid 7d)'},
                    'user': {'type': 'object'},
                }
            }
        },
        examples=[
            OpenApiExample(
                'Admin Login',
                value={'username': 'admin_user', 'password': 'Admin@123'},
                request_only=True,
            ),
            OpenApiExample(
                'Analyst Login',
                value={'username': 'analyst_user', 'password': 'Analyst@123'},
                request_only=True,
            ),
            OpenApiExample(
                'Viewer Login',
                value={'username': 'viewer_user', 'password': 'Viewer@123'},
                request_only=True,
            ),
        ]
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(
            username=serializer.validated_data['username'],
            password=serializer.validated_data['password']
        )

        if not user:
            return Response(
                {'error': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            return Response(
                {'error': 'Your account has been deactivated. Contact an admin.'},
                status=status.HTTP_403_FORBIDDEN
            )

        refresh = RefreshToken.for_user(user)
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserProfileSerializer(user).data,
        }, status=status.HTTP_200_OK)


class RefreshTokenView(APIView):
    """Refresh access token using a valid refresh token."""
    permission_classes = [AllowAny]

    @extend_schema(
        tags=['Auth'],
        summary='Refresh Token',
        request={
            'type': 'object',
            'properties': {'refresh': {'type': 'string'}},
            'required': ['refresh']
        },
        responses={200: {'type': 'object', 'properties': {'access': {'type': 'string'}}}}
    )
    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({'error': 'Refresh token required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(refresh_token)
            return Response({'access': str(token.access_token)}, status=status.HTTP_200_OK)
        except TokenError as e:
            return Response({'error': str(e)}, status=status.HTTP_401_UNAUTHORIZED)


class LogoutView(APIView):
    """Logout by blacklisting the refresh token."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Auth'],
        summary='Logout',
        request={
            'type': 'object',
            'properties': {'refresh': {'type': 'string'}},
            'required': ['refresh']
        },
        responses={200: {'type': 'object', 'properties': {'message': {'type': 'string'}}}}
    )
    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({'error': 'Refresh token required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)
        except TokenError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ProfileView(APIView):
    """Get or update the currently authenticated user's profile."""
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=['Auth'],
        summary='Get My Profile',
        responses={200: UserProfileSerializer}
    )
    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)

    @extend_schema(
        tags=['Auth'],
        summary='Update My Profile',
        request=UpdateUserSerializer,
        responses={200: UserProfileSerializer}
    )
    def patch(self, request):
        serializer = UpdateUserSerializer(
            request.user, data=request.data, partial=True
        )
        if serializer.is_valid():
            # Users cannot change their own role
            serializer.validated_data.pop('role', None)
            serializer.save()
            return Response(UserProfileSerializer(request.user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
