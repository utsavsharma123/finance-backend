import django_filters
from .models import FinancialRecord


class FinancialRecordFilter(django_filters.FilterSet):
    date_from = django_filters.DateFilter(field_name='date', lookup_expr='gte', label='Date from (YYYY-MM-DD)')
    date_to = django_filters.DateFilter(field_name='date', lookup_expr='lte', label='Date to (YYYY-MM-DD)')
    amount_min = django_filters.NumberFilter(field_name='amount', lookup_expr='gte', label='Min amount')
    amount_max = django_filters.NumberFilter(field_name='amount', lookup_expr='lte', label='Max amount')
    type = django_filters.ChoiceFilter(choices=FinancialRecord.TYPE_CHOICES)
    category = django_filters.ChoiceFilter(choices=FinancialRecord.CATEGORY_CHOICES)

    class Meta:
        model = FinancialRecord
        fields = ['type', 'category', 'date_from', 'date_to', 'amount_min', 'amount_max']
