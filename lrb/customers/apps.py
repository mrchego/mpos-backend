from django.apps import AppConfig


class CustomersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.customers"
    label = "customers"

    def ready(self):
        from lrb.core.money.usage import register_money_usage
        from lrb.customers import signals
        from lrb.customers.models import Customer
        from lrb.customers.services.convert_money import convert_customer_money

        signals.connect()
        register_money_usage(
            name="customers",
            has_data=lambda *, company: Customer.objects.filter(company=company).exists(),
            convert=convert_customer_money,
        )
