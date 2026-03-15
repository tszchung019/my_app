from rest_framework import serializers
from .models import Customers, Orders


class OrderSerializer(serializers.ModelSerializer):
    customer = serializers.StringRelatedField()

    class Meta:
        model = Orders
        fields = ['id', 'order_date', 'customer', 'product_name', 'quantity', 'unit_price']


class CustomerSerializer(serializers.ModelSerializer):
    customerorder = OrderSerializer(many=True, read_only=True)

    class Meta:
        model = Customers
        fields = [
            'id',
            'firstname',
            'surname',
            'email',
            'status',
            'customerorder',
        ]
