from django.contrib import admin
from .models import Customers, Orders


class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "firstname", "surname", "email", "status")


class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "order_date", "customer", "product_name", "quantity", "unit_price")


admin.site.register(Customers, CustomerAdmin)
admin.site.register(Orders, OrderAdmin)