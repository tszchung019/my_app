import csv
import os
import logging
from datetime import datetime

from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    name="customers.tasks.export_active_customers_orders",
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    acks_late=True,
)
def export_active_customers_orders(self):
    """
    Exports all active customers and their orders to a timestamped CSV file.
    Saved to MEDIA_ROOT/exports/.

    Triggered by Celery Beat on a schedule, or manually via:
        from customers.tasks import export_active_customers_orders
        export_active_customers_orders.delay()
    """

    from customers.models import Customers, Orders

    logger.info("Starting export task — run %s of %s", self.request.retries + 1, self.max_retries + 1)

    try:
        active_customers = (
            Customers.objects
            .filter(status="Active")
            .order_by("surname", "firstname")
        )

        if not active_customers.exists():
            logger.warning("No active customers found — export skipped.")
            return {"status": "skipped", "reason": "No active customers found"}

        orders = (
            Orders.objects
            .filter(customer__status="Active")
            .select_related("customer")
            .order_by("customer__surname", "customer__firstname", "order_date")
        )

        export_dir = os.path.join(settings.MEDIA_ROOT, "exports")
        os.makedirs(export_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename  = f"active_customers_orders_{timestamp}.csv"
        filepath  = os.path.join(export_dir, filename)

        fieldnames = [
            "customer_id",
            "name",               # ← replaces separate firstname and surname fields
            "email",
            "customer_status",
            "order_id",
            "order_date",
            "product_name",
            "quantity",
            "unit_price",
            "order_total",
        ]

        customers_with_orders = set()
        rows_written = 0

        with open(filepath, mode="w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            if orders.exists():
                for order in orders:
                    writer.writerow({
                        "customer_id":     str(order.customer.id),
                        "name":            f"{order.customer.firstname} {order.customer.surname}",
                        "email":           order.customer.email,
                        "customer_status": order.customer.status,
                        "order_id":        str(order.id),
                        "order_date":      order.order_date.strftime("%Y-%m-%d"),
                        "product_name":    order.product_name,
                        "quantity":        order.quantity,
                        "unit_price":      float(order.unit_price),
                        "order_total":     round(float(order.unit_price) * order.quantity, 2),
                    })
                    customers_with_orders.add(order.customer.id)
                    rows_written += 1

            for customer in active_customers:
                if customer.id not in customers_with_orders:
                    writer.writerow({
                        "customer_id":     str(customer.id),
                        "name":            f"{customer.firstname} {customer.surname}",
                        "email":           customer.email,
                        "customer_status": customer.status,
                        "order_id":        "",
                        "order_date":      "",
                        "product_name":    "No orders",
                        "quantity":        "",
                        "unit_price":      "",
                        "order_total":     "",
                    })
                    rows_written += 1

        cutoff = datetime.now().timestamp() - (30 * 24 * 60 * 60)
        deleted_files = []
        for old_file in os.scandir(export_dir):
            if old_file.is_file() and old_file.stat().st_mtime < cutoff:
                os.remove(old_file.path)
                deleted_files.append(old_file.name)

        if deleted_files:
            logger.info("Deleted %s old export(s): %s", len(deleted_files), deleted_files)

        summary = {
            "status":           "success",
            "filepath":         filepath,
            "active_customers": active_customers.count(),
            "orders_exported":  orders.count(),
            "rows_written":     rows_written,
            "completed_at":     timezone.now().isoformat(),
        }

        logger.info(
            "Export complete — %s rows written to %s (%s customers, %s orders)",
            rows_written,
            filename,
            active_customers.count(),
            orders.count(),
        )

        return summary

    except Exception as exc:
        logger.error("Export task failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc)