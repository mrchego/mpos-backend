from django.apps import AppConfig


class SalesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.sales"
    label = "sales"

    def ready(self):
        from lrb.core.money.usage import register_money_usage
        from lrb.sales.models import Order, Shift
        from lrb.sales.services.convert_money import convert_sales_money

        register_money_usage(
            name="sales",
            has_data=lambda *, company: (
                Order.objects.filter(company=company).exists()
                or Shift.objects.filter(company=company).exists()
            ),
            convert=convert_sales_money,
        )
