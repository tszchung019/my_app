from django.urls import path
from .views import get_customer, get_order

urlpatterns = [
    path('customers/<uuid:customer_id>/', get_customer, name='customer-detail'),
    path('orders/<uuid:order_id>/', get_order, name='order-detail'),
]