from django.urls import path
from .user_views import (
    UserListCreateView, UserDetailView,
    ChangeUserRoleView, ChangeUserStatusView
)

urlpatterns = [
    path('', UserListCreateView.as_view(), name='user-list-create'),
    path('<int:pk>/', UserDetailView.as_view(), name='user-detail'),
    path('<int:pk>/role/', ChangeUserRoleView.as_view(), name='user-change-role'),
    path('<int:pk>/status/', ChangeUserStatusView.as_view(), name='user-change-status'),
]
