from django.db import migrations


def create_beat_schedule(apps, schema_editor):
    from django.utils import timezone
    from datetime import timedelta
    from django_celery_beat.models import CrontabSchedule, PeriodicTask

    def next_midnight():
        now = timezone.now()
        return (now + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

    daily_midnight, _ = CrontabSchedule.objects.get_or_create(
        minute="0",
        hour="0",
        day_of_week="*",
        day_of_month="*",
        month_of_year="*",
    )

    PeriodicTask.objects.get_or_create(
        name="Daily export — active customers and orders",
        defaults={
            "task":       "customers.tasks.export_active_customers_orders",
            "crontab":    daily_midnight,
            "enabled":    True,
            "start_time": next_midnight(),
        }
    )


def remove_beat_schedule(apps, schema_editor):
    from django_celery_beat.models import PeriodicTask
    PeriodicTask.objects.filter(
        name="Daily export — active customers and orders"
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0001_initial"),
        ("django_celery_beat", "0018_improve_crontab_helptext"),
    ]

    operations = [
        migrations.RunPython(create_beat_schedule, reverse_code=remove_beat_schedule)
    ]