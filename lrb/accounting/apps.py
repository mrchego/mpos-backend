from django.apps import AppConfig


class AccountingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "lrb.accounting"
    label = "accounting"

    def ready(self):
        from lrb.accounting.models import Expense, RecurringExpense
        from lrb.accounting.services.convert_money import convert_accounting_money
        from lrb.core.money.usage import register_money_usage

        register_money_usage(
            name="accounting",
            has_data=lambda *, company: (
                Expense.objects.filter(company=company).exists()
                or RecurringExpense.objects.filter(company=company).exists()
            ),
            convert=convert_accounting_money,
        )
