from django.http import HttpResponse
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Customers, Orders
from .serializers import CustomerSerializer, OrderSerializer


def members(request):
    return HttpResponse("Hello world!")


@api_view(['GET'])
def get_customer(request):
    try:
        customer = Customers.objects.get(id=request.GET['customerId'])
        serializer = CustomerSerializer(customer, many=False)
        data = {'customer': serializer.data}
        return Response(data)
    except Exception as e:
        # Log the exception for debugging
        print(f"Error fetching customer: {e}")
        return Response({'error': 'Internal Server Error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_order(request):
    try:
        order = Orders.objects.get(id=request.GET['orderId'])
        serializer = OrderSerializer(order, many=False)
        data = {'order': serializer.data}
        return Response(data)
    except Exception as e:
        # Log the exception for debugging
        print(f"Error fetching order: {e}")
        return Response({'error': 'Internal Server Error'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)