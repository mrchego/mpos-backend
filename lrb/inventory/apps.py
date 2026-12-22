from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class InventoryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.inventory"
    label = "inventory"
    verbose_name = _("Inventory")

    def ready(self):
        from lrb.core.money.usage import register_money_usage
        from lrb.inventory import signals
        from lrb.inventory.models import StockItem
        from lrb.inventory.services.convert_inventory_costs import convert_inventory_costs

        signals.connect()

        # Costs are money too: switching the company currency must convert them.
        register_money_usage(
            name="inventory",
            has_data=lambda *, company: StockItem.objects.filter(company=company).exists(),
            convert=convert_inventory_costs,
        )
