from django.contrib import admin
from .models import FinancialRecord


@admin.register(FinancialRecord)
class FinancialRecordAdmin(admin.ModelAdmin):
    list_display = ['id', 'type', 'category', 'amount', 'date', 'created_by', 'is_deleted']
    list_filter = ['type', 'category', 'is_deleted']
    search_fields = ['notes', 'category']
    date_hierarchy = 'date'
