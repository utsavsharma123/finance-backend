from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Count, Avg, Q
from django.db.models.functions import TruncMonth, TruncWeek
from django.utils import timezone
from datetime import date, timedelta
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes

from records.models import FinancialRecord
from users.permissions import IsAnalystOrAdmin


def get_active_records():
    return FinancialRecord.objects.filter(is_deleted=False)


class DashboardSummaryView(APIView):
    """Overall financial summary — totals, balance, record count."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin]

    @extend_schema(
        tags=['Dashboard'],
        summary='Overall Summary',
        description='''
Returns a high-level financial summary.

**Access:** Analyst, Admin

Returns:
- Total income, total expenses, net balance
- Record counts by type
- Average transaction amounts
        ''',
        responses={
            200: {
                'type': 'object',
                'properties': {
                    'total_income': {'type': 'number'},
                    'total_expenses': {'type': 'number'},
                    'net_balance': {'type': 'number'},
                    'total_records': {'type': 'integer'},
                    'income_count': {'type': 'integer'},
                    'expense_count': {'type': 'integer'},
                    'avg_income': {'type': 'number'},
                    'avg_expense': {'type': 'number'},
                }
            }
        }
    )
    def get(self, request):
        records = get_active_records()

        income_data = records.filter(type='income').aggregate(
            total=Sum('amount'), count=Count('id'), avg=Avg('amount')
        )
        expense_data = records.filter(type='expense').aggregate(
            total=Sum('amount'), count=Count('id'), avg=Avg('amount')
        )

        total_income = income_data['total'] or 0
        total_expenses = expense_data['total'] or 0

        return Response({
            'total_income': float(total_income),
            'total_expenses': float(total_expenses),
            'net_balance': float(total_income - total_expenses),
            'total_records': records.count(),
            'income_count': income_data['count'] or 0,
            'expense_count': expense_data['count'] or 0,
            'avg_income': round(float(income_data['avg'] or 0), 2),
            'avg_expense': round(float(expense_data['avg'] or 0), 2),
        })


class CategorySummaryView(APIView):
    """Breakdown of totals grouped by category."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin]

    @extend_schema(
        tags=['Dashboard'],
        summary='Category-wise Breakdown',
        description='''
Returns total amounts grouped by category and type.

**Access:** Analyst, Admin

Optionally filter by `type` (income or expense).
        ''',
        parameters=[
            OpenApiParameter('type', OpenApiTypes.STR, description='Filter: income or expense'),
        ],
        responses={200: {'type': 'object'}}
    )
    def get(self, request):
        records = get_active_records()

        record_type = request.query_params.get('type')
        if record_type in ['income', 'expense']:
            records = records.filter(type=record_type)

        breakdown = (
            records
            .values('category', 'type')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('type', '-total')
        )

        # Structure by type
        result = {'income': [], 'expense': []}
        for item in breakdown:
            result[item['type']].append({
                'category': item['category'],
                'total': float(item['total']),
                'count': item['count'],
            })

        return Response(result)


class MonthlyTrendView(APIView):
    """Monthly income and expense trends."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin]

    @extend_schema(
        tags=['Dashboard'],
        summary='Monthly Trends',
        description='''
Returns monthly totals for income and expenses over the past N months.

**Access:** Analyst, Admin

Use `months` param to control how many months back to show (default 6, max 24).
        ''',
        parameters=[
            OpenApiParameter('months', OpenApiTypes.INT, description='Number of months (default 6, max 24)'),
        ],
        responses={200: {'type': 'array'}}
    )
    def get(self, request):
        months = min(int(request.query_params.get('months', 6)), 24)
        start_date = date.today().replace(day=1) - timedelta(days=30 * months)

        records = get_active_records().filter(date__gte=start_date)

        monthly_data = (
            records
            .annotate(month=TruncMonth('date'))
            .values('month', 'type')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('month', 'type')
        )

        # Pivot into {month: {income: x, expense: y}}
        pivot = {}
        for item in monthly_data:
            key = item['month'].strftime('%Y-%m')
            if key not in pivot:
                pivot[key] = {'month': key, 'income': 0, 'expense': 0,
                              'income_count': 0, 'expense_count': 0}
            pivot[key][item['type']] = float(item['total'])
            pivot[key][f"{item['type']}_count"] = item['count']

        result = sorted(pivot.values(), key=lambda x: x['month'])

        # Add net for each month
        for row in result:
            row['net'] = round(row['income'] - row['expense'], 2)

        return Response(result)


class WeeklyTrendView(APIView):
    """Weekly income and expense trends for recent weeks."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin]

    @extend_schema(
        tags=['Dashboard'],
        summary='Weekly Trends',
        description='Returns weekly totals for income and expenses. **Analyst/Admin only.**',
        parameters=[
            OpenApiParameter('weeks', OpenApiTypes.INT, description='Number of weeks (default 8, max 52)'),
        ],
        responses={200: {'type': 'array'}}
    )
    def get(self, request):
        weeks = min(int(request.query_params.get('weeks', 8)), 52)
        start_date = date.today() - timedelta(weeks=weeks)

        records = get_active_records().filter(date__gte=start_date)

        weekly_data = (
            records
            .annotate(week=TruncWeek('date'))
            .values('week', 'type')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('week', 'type')
        )

        pivot = {}
        for item in weekly_data:
            key = item['week'].strftime('%Y-%W')
            if key not in pivot:
                pivot[key] = {'week': key, 'income': 0, 'expense': 0}
            pivot[key][item['type']] = float(item['total'])

        result = sorted(pivot.values(), key=lambda x: x['week'])
        for row in result:
            row['net'] = round(row['income'] - row['expense'], 2)

        return Response(result)


class RecentActivityView(APIView):
    """Most recent financial records."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin]

    @extend_schema(
        tags=['Dashboard'],
        summary='Recent Activity',
        description='Returns the most recent financial records. **Analyst/Admin only.**',
        parameters=[
            OpenApiParameter('limit', OpenApiTypes.INT, description='Number of records to return (default 10, max 50)'),
        ],
        responses={200: {'type': 'array'}}
    )
    def get(self, request):
        limit = min(int(request.query_params.get('limit', 10)), 50)
        records = get_active_records().order_by('-date', '-created_at')[:limit]

        from records.serializers import FinancialRecordSerializer
        return Response(FinancialRecordSerializer(records, many=True).data)


class TopCategoriesView(APIView):
    """Top spending and earning categories."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin]

    @extend_schema(
        tags=['Dashboard'],
        summary='Top Categories',
        description='Returns the top N categories by total amount for income and expenses. **Analyst/Admin only.**',
        parameters=[
            OpenApiParameter('limit', OpenApiTypes.INT, description='Top N categories (default 5)'),
        ],
        responses={200: {'type': 'object'}}
    )
    def get(self, request):
        limit = min(int(request.query_params.get('limit', 5)), 20)
        records = get_active_records()

        top_income = (
            records.filter(type='income')
            .values('category')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('-total')[:limit]
        )

        top_expense = (
            records.filter(type='expense')
            .values('category')
            .annotate(total=Sum('amount'), count=Count('id'))
            .order_by('-total')[:limit]
        )

        return Response({
            'top_income_categories': [
                {'category': i['category'], 'total': float(i['total']), 'count': i['count']}
                for i in top_income
            ],
            'top_expense_categories': [
                {'category': i['category'], 'total': float(i['total']), 'count': i['count']}
                for i in top_expense
            ],
        })


class DateRangeSummaryView(APIView):
    """Summary for a custom date range."""
    permission_classes = [IsAuthenticated, IsAnalystOrAdmin]

    @extend_schema(
        tags=['Dashboard'],
        summary='Date Range Summary',
        description='Returns income/expense summary for a specific date range. **Analyst/Admin only.**',
        parameters=[
            OpenApiParameter('date_from', OpenApiTypes.DATE, required=True, description='Start date YYYY-MM-DD'),
            OpenApiParameter('date_to', OpenApiTypes.DATE, required=True, description='End date YYYY-MM-DD'),
        ],
        responses={200: {'type': 'object'}}
    )
    def get(self, request):
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        if not date_from or not date_to:
            return Response(
                {'error': 'Both date_from and date_to are required. Format: YYYY-MM-DD'},
                status=400
            )

        try:
            from datetime import datetime
            date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
            date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': 'Invalid date format. Use YYYY-MM-DD.'}, status=400)

        if date_from > date_to:
            return Response({'error': 'date_from must be before date_to.'}, status=400)

        records = get_active_records().filter(date__range=[date_from, date_to])

        income = records.filter(type='income').aggregate(total=Sum('amount'), count=Count('id'))
        expense = records.filter(type='expense').aggregate(total=Sum('amount'), count=Count('id'))

        total_income = float(income['total'] or 0)
        total_expense = float(expense['total'] or 0)

        return Response({
            'date_from': str(date_from),
            'date_to': str(date_to),
            'total_income': total_income,
            'total_expenses': total_expense,
            'net_balance': round(total_income - total_expense, 2),
            'income_count': income['count'] or 0,
            'expense_count': expense['count'] or 0,
            'total_records': records.count(),
        })
