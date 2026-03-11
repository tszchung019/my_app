from django.urls import path
from . import views

urlpatterns = [
    path('customers/', views.members, name='customers'),
    path('api/get_customer', views.get_customer, name='get_customer'),
    path('api/get_order', views.get_order, name='get_order'),
]