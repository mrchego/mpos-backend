from lrb.invoicing.amounts import credit_note_label, invoice_label
from lrb.invoicing.graphql import types


def row_type(i) -> types.SalesInvoiceRowType:
    return types.SalesInvoiceRowType(
        id=i.pk, number=invoice_label(i.number), status=i.status, customer_name=i.customer.name,
        total=i.total, credited=i.credited, issued_on=i.issued_on, due_date=i.due_date,
    )


def invoice_type(i, *, lines, notes) -> types.SalesInvoiceType:
    c = i.customer
    return types.SalesInvoiceType(
        id=i.pk, number=invoice_label(i.number), status=i.status,
        customer_id=c.pk, customer_name=c.name, customer_phone=c.phone,
        customer_address=c.address, customer_tax_id=c.tax_id,
        due_days=i.due_days, issued_on=i.issued_on, due_date=i.due_date,
        note=i.note, void_reason=i.void_reason, total=i.total,
        credited=sum((n.amount for n in notes), 0),
        lines=[types.SalesInvoiceLineType(
            id=x.pk, description=x.description, quantity=x.quantity,
            unit_price=x.unit_price, total=x.total) for x in lines],
        credit_notes=[types.SalesCreditNoteType(
            id=n.pk, number=credit_note_label(n.number), amount=n.amount,
            reason=n.reason, issued_on=n.issued_on) for n in notes],
    )
