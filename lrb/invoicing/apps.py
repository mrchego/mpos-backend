from django.apps import AppConfig


class InvoicingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.invoicing"
    label = "invoicing"

    def ready(self):
        from lrb.core.money.usage import register_money_usage
        from lrb.invoicing import signals
        from lrb.invoicing.models import Invoice
        from lrb.invoicing.services.convert_money import convert_invoicing_money

        signals.connect()
        register_money_usage(
            name="invoicing",
            has_data=lambda *, company: Invoice.objects.filter(company=company).exists(),
            convert=convert_invoicing_money,
        )
