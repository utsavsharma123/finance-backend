from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import User
from .permissions import IsAdmin
from .serializers import (
    UserSerializer, CreateUserSerializer,
    UpdateUserSerializer, ChangeRoleSerializer, ChangeStatusSerializer
)


class UserListCreateView(APIView):
    """List all users or create a new user. Admin only."""
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(
        tags=['Users'],
        summary='List All Users',
        description='Returns a list of all users. **Admin only.**',
        parameters=[
            OpenApiParameter('role', OpenApiTypes.STR, description='Filter by role: viewer, analyst, admin'),
            OpenApiParameter('is_active', OpenApiTypes.BOOL, description='Filter by active status'),
        ],
        responses={200: UserSerializer(many=True)}
    )
    def get(self, request):
        users = User.objects.all()

        role = request.query_params.get('role')
        if role:
            users = users.filter(role=role)

        is_active = request.query_params.get('is_active')
        if is_active is not None:
            users = users.filter(is_active=is_active.lower() == 'true')

        serializer = UserSerializer(users, many=True)
        return Response({'count': users.count(), 'results': serializer.data})

    @extend_schema(
        tags=['Users'],
        summary='Create User',
        description='Create a new user with a specific role. **Admin only.**',
        request=CreateUserSerializer,
        responses={201: UserSerializer}
    )
    def post(self, request):
        serializer = CreateUserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserDetailView(APIView):
    """Retrieve, update, or delete a specific user. Admin only."""
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(
        tags=['Users'],
        summary='Get User by ID',
        responses={200: UserSerializer}
    )
    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        return Response(UserSerializer(user).data)

    @extend_schema(
        tags=['Users'],
        summary='Update User',
        request=UpdateUserSerializer,
        responses={200: UserSerializer}
    )
    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = UpdateUserSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(UserSerializer(user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        tags=['Users'],
        summary='Delete User',
        responses={204: None}
    )
    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user == request.user:
            return Response(
                {'error': 'You cannot delete your own account.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChangeUserRoleView(APIView):
    """Change the role of a specific user. Admin only."""
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(
        tags=['Users'],
        summary='Change User Role',
        description='Change a user\'s role to viewer, analyst, or admin. **Admin only.**',
        request=ChangeRoleSerializer,
        responses={200: UserSerializer}
    )
    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = ChangeRoleSerializer(data=request.data)
        if serializer.is_valid():
            user.role = serializer.validated_data['role']
            user.save()
            return Response(UserSerializer(user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChangeUserStatusView(APIView):
    """Activate or deactivate a user account. Admin only."""
    permission_classes = [IsAuthenticated, IsAdmin]

    @extend_schema(
        tags=['Users'],
        summary='Activate / Deactivate User',
        description='Toggle user account active status. **Admin only.**',
        request=ChangeStatusSerializer,
        responses={200: UserSerializer}
    )
    def patch(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user == request.user:
            return Response(
                {'error': 'You cannot deactivate your own account.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer = ChangeStatusSerializer(data=request.data)
        if serializer.is_valid():
            user.is_active = serializer.validated_data['is_active']
            user.save()
            return Response(UserSerializer(user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
