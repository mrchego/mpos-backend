from django.apps import AppConfig


class TransfersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.transfers"
    label = "transfers"

    def ready(self):
        from lrb.core.money.usage import register_money_usage
        from lrb.transfers.models import StockTransferLine
        from lrb.transfers.services.convert_transfer_costs import convert_transfer_costs

        register_money_usage(
            name="transfers",
            has_data=lambda *, company: StockTransferLine.objects.filter(
                transfer__company=company
            ).exists(),
            convert=convert_transfer_costs,
        )
