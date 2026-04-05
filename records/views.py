from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter, SearchFilter

from .models import FinancialRecord
from .serializers import FinancialRecordSerializer, CreateUpdateRecordSerializer
from .filters import FinancialRecordFilter
from users.permissions import IsAdmin, IsAnalystOrAdmin, IsAnyAuthenticatedRole


class RecordPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class FinancialRecordListCreateView(APIView):
    """List financial records (all roles) or create a new one (Analyst/Admin)."""

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated(), IsAnalystOrAdmin()]
        return [IsAuthenticated(), IsAnyAuthenticatedRole()]

    @extend_schema(
        tags=['Records'],
        summary='List Financial Records',
        description='''
Returns all active (non-deleted) financial records.

**Access:** Viewer, Analyst, Admin

**Filters:**
- `type` — income or expense
- `category` — salary, rent, food, transport, etc.
- `date_from` / `date_to` — date range (YYYY-MM-DD)
- `amount_min` / `amount_max` — amount range
- `search` — search in notes
- `ordering` — sort by date, amount, created_at (prefix `-` for descending)
        ''',
        parameters=[
            OpenApiParameter('type', OpenApiTypes.STR, description='income or expense'),
            OpenApiParameter('category', OpenApiTypes.STR, description='e.g. salary, food, rent'),
            OpenApiParameter('date_from', OpenApiTypes.DATE, description='Start date YYYY-MM-DD'),
            OpenApiParameter('date_to', OpenApiTypes.DATE, description='End date YYYY-MM-DD'),
            OpenApiParameter('amount_min', OpenApiTypes.FLOAT, description='Minimum amount'),
            OpenApiParameter('amount_max', OpenApiTypes.FLOAT, description='Maximum amount'),
            OpenApiParameter('search', OpenApiTypes.STR, description='Search in notes'),
            OpenApiParameter('ordering', OpenApiTypes.STR, description='Order by: date, amount, -date, -amount'),
            OpenApiParameter('page', OpenApiTypes.INT, description='Page number'),
            OpenApiParameter('page_size', OpenApiTypes.INT, description='Results per page (max 100)'),
        ],
        responses={200: FinancialRecordSerializer(many=True)}
    )
    def get(self, request):
        queryset = FinancialRecord.objects.filter(is_deleted=False).select_related('created_by')

        # Apply filters
        filterset = FinancialRecordFilter(request.query_params, queryset=queryset)
        if filterset.is_valid():
            queryset = filterset.qs

        # Search in notes
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(notes__icontains=search)

        # Ordering
        ordering = request.query_params.get('ordering', '-date')
        allowed_orderings = ['date', '-date', 'amount', '-amount', 'created_at', '-created_at']
        if ordering in allowed_orderings:
            queryset = queryset.order_by(ordering)

        # Pagination
        paginator = RecordPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = FinancialRecordSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    @extend_schema(
        tags=['Records'],
        summary='Create Financial Record',
        description='Create a new financial record. **Analyst/Admin only.**',
        request=CreateUpdateRecordSerializer,
        responses={201: FinancialRecordSerializer}
    )
    def post(self, request):
        serializer = CreateUpdateRecordSerializer(data=request.data)
        if serializer.is_valid():
            record = serializer.save(created_by=request.user)
            return Response(
                FinancialRecordSerializer(record).data,
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class FinancialRecordDetailView(APIView):
    """Get, update, or delete a specific financial record."""

    def get_permissions(self):
        if self.request.method == 'DELETE':
            return [IsAuthenticated(), IsAdmin()]
        if self.request.method in ['PUT', 'PATCH']:
            return [IsAuthenticated(), IsAnalystOrAdmin()]
        return [IsAuthenticated(), IsAnyAuthenticatedRole()]

    def get_object(self, pk):
        return get_object_or_404(FinancialRecord, pk=pk, is_deleted=False)

    @extend_schema(
        tags=['Records'],
        summary='Get Record by ID',
        description='Retrieve a specific financial record. **All roles.**',
        responses={200: FinancialRecordSerializer}
    )
    def get(self, request, pk):
        record = self.get_object(pk)
        return Response(FinancialRecordSerializer(record).data)

    @extend_schema(
        tags=['Records'],
        summary='Update Record',
        description='Fully update a financial record. **Analyst/Admin only.**',
        request=CreateUpdateRecordSerializer,
        responses={200: FinancialRecordSerializer}
    )
    def put(self, request, pk):
        record = self.get_object(pk)
        serializer = CreateUpdateRecordSerializer(record, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(FinancialRecordSerializer(record).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        tags=['Records'],
        summary='Partial Update Record',
        description='Partially update a financial record. **Analyst/Admin only.**',
        request=CreateUpdateRecordSerializer,
        responses={200: FinancialRecordSerializer}
    )
    def patch(self, request, pk):
        record = self.get_object(pk)
        serializer = CreateUpdateRecordSerializer(record, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(FinancialRecordSerializer(record).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        tags=['Records'],
        summary='Delete Record (Soft Delete)',
        description='Soft-deletes a record — it is hidden but not removed from the database. **Admin only.**',
        responses={200: {'type': 'object', 'properties': {'message': {'type': 'string'}}}}
    )
    def delete(self, request, pk):
        record = self.get_object(pk)
        record.is_deleted = True
        record.deleted_at = timezone.now()
        record.deleted_by = request.user
        record.save()
        return Response({'message': f'Record #{pk} has been deleted.'}, status=status.HTTP_200_OK)
