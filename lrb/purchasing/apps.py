from django.apps import AppConfig


class PurchasingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.purchasing"
    label = "purchasing"

    def ready(self):
        from lrb.core.money.usage import register_money_usage
        from lrb.purchasing.models import Purchase
        from lrb.purchasing.services.convert_costs import convert_purchase_money

        register_money_usage(
            name="purchasing",
            has_data=lambda *, company: Purchase.objects.filter(company=company).exists(),
            convert=convert_purchase_money,
        )
