from django.apps import AppConfig


class StocktakeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.stocktake"
    label = "stocktake"

    def ready(self):
        from lrb.core.money.usage import register_money_usage
        from lrb.stocktake.models import StockTakeLine
        from lrb.stocktake.services.convert_stock_take_costs import convert_stock_take_costs

        register_money_usage(
            name="stocktake.line_costs",
            has_data=lambda company: StockTakeLine.objects.filter(
                stock_take__company=company, unit_cost__gt=0
            ).exists(),
            convert=convert_stock_take_costs,
        )
