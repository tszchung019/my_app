import uuid
import re

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator, MinValueValidator
from django.db import models

# ──────────────────────────────────────────────
# COMPILED PATTERNS
# ──────────────────────────────────────────────

sql_injection_pattern = re.compile(
    r"(--|;|\/\*|\*\/|xp_|union[\s(]|select[\s(]|insert[\s(]|drop[\s(]"
    r"|delete[\s(]|update[\s(]|exec[\s(]|execute[\s(]|or\s+\d+=\d+"
    r"|and\s+\d+=\d+|0x[0-9a-fA-F]+)",
    re.IGNORECASE
)

# ──────────────────────────────────────────────
# FIELD VALIDATORS
# ──────────────────────────────────────────────

name_validator = RegexValidator(
    regex=r"^[a-zA-ZÀ-ÿ'.]+$",
    message="Only letters, apostrophes ('), and periods (.) are allowed."
)

product_name_validator = RegexValidator(
    regex=r"^[a-zA-Z0-9À-ÿ\s'.,-]+$",
    message="Product name contains invalid characters."
)


# ──────────────────────────────────────────────
# HELPER
# ──────────────────────────────────────────────

def check_sql_injection(value, field_name):
    """Reusable SQL injection check — raises ValidationError if triggered."""
    if sql_injection_pattern.search(str(value)):
        raise ValidationError({
            field_name: f"{field_name.replace('_', ' ').title()} contains forbidden patterns."
        })


# ──────────────────────────────────────────────
# MODELS
# ──────────────────────────────────────────────

class Customers(models.Model):
    STATUS_CHOICES = [
        ('Archived', 'Archived'),
        ('Active', 'Active'),
        ('Suspended', 'Suspended'),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    firstname = models.CharField(
        max_length=255,
        validators=[name_validator]
    )
    surname = models.CharField(
        max_length=63,
        validators=[name_validator]
    )
    email = models.EmailField(
        max_length=255,
        unique=True
    )
    status = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        default='Active'
    )

    class Meta:
        verbose_name = "Customer"
        verbose_name_plural = "Customers"
        ordering = ["surname", "firstname"]
        constraints = [
            # DB-level guard — catches writes that bypass the ORM entirely
            models.CheckConstraint(
                condition=~models.Q(firstname__regex=r".*(--|;|/\*|\*/|xp_).*"),
                name="customers_firstname_no_sql"
            ),
            models.CheckConstraint(
                condition=~models.Q(surname__regex=r".*(--|;|/\*|\*/|xp_).*"),
                name="customers_surname_no_sql"
            ),
            models.CheckConstraint(
                condition=~models.Q(email__regex=r".*(--|;|/\*|\*/|xp_).*"),
                name="customers_email_no_sql"
            ),
        ]

    def __str__(self):
        return f"{self.firstname} {self.surname}"

    def clean(self):
        # Field validators handle firstname/surname format.
        # clean() handles the SQL injection check — a cross-cutting concern
        # not suitable for a single field validator.
        check_sql_injection(self.firstname, "firstname")
        check_sql_injection(self.surname, "surname")
        check_sql_injection(self.email, "email")

    def save(self, *args, **kwargs):
        # full_clean() runs in this order:
        #   1. clean_fields()  — runs all field validators (name_validator etc.)
        #   2. clean()         — runs our cross-field / SQL injection logic
        #   3. validate_unique() — enforces unique=True constraints (e.g. email)
        self.full_clean()
        super().save(*args, **kwargs)


class Orders(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    order_date = models.DateField(
        auto_now_add=True
    )
    customer = models.ForeignKey(
        Customers,
        on_delete=models.CASCADE,
        related_name='customerorder',
    )
    product_name = models.CharField(
        max_length=255,
        validators=[product_name_validator]
    )
    quantity = models.IntegerField(
        validators=[MinValueValidator(1, message="Quantity must be at least 1.")]
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.009, message="Unit price must be greater than 0.")]
    )

    class Meta:
        verbose_name = "Order"
        verbose_name_plural = "Orders"
        ordering = ["-order_date"]
        constraints = [
            # DB-level guards
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name="orders_quantity_gte_1"
            ),
            models.CheckConstraint(
                condition=models.Q(unit_price__gt=0),
                name="orders_unit_price_gt_0"
            ),
            models.CheckConstraint(
                condition=~models.Q(product_name__regex=r".*(--|;|/\*|\*/|xp_).*"),
                name="orders_product_name_no_sql"
            ),
        ]

    def __str__(self):
        return str(self.id)

    def clean(self):
        check_sql_injection(self.product_name, "product_name")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)