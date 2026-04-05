from django.urls import path
from .views import (
    DashboardSummaryView,
    CategorySummaryView,
    MonthlyTrendView,
    WeeklyTrendView,
    RecentActivityView,
    TopCategoriesView,
    DateRangeSummaryView,
)

urlpatterns = [
    path('summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),
    path('categories/', CategorySummaryView.as_view(), name='dashboard-categories'),
    path('trends/monthly/', MonthlyTrendView.as_view(), name='dashboard-monthly'),
    path('trends/weekly/', WeeklyTrendView.as_view(), name='dashboard-weekly'),
    path('recent/', RecentActivityView.as_view(), name='dashboard-recent'),
    path('top-categories/', TopCategoriesView.as_view(), name='dashboard-top-categories'),
    path('range/', DateRangeSummaryView.as_view(), name='dashboard-range'),
]
