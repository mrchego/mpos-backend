"""Fixtures for the inventory DB tests, built from the project's REAL services.

Why not a fresh company per test: create_company() builds a real Postgres schema and runs
every tenant migration (seconds). So ONE company is created per test session (committed),
and each test then runs inside that company's schema using pytest-django's normal
rolled-back transaction. Data a test creates disappears with the rollback; the schema and
the company stay until the session ends, when they are dropped.

If your own `w` fixture already does this, delete this file and add three fixtures named
`company`, `branch`, `user` (and `other_branch`) that return the same things.
"""
import pytest
from django.db import connection
from django_tenants.utils import tenant_context

from lrb.accounts.services.create_user import create_user
from lrb.branches.models import Branch
from lrb.branches.services.create_branch import create_branch
from lrb.company.models.company import Company
from lrb.company.services.create_company import create_company

_SLUG = "inventorytests"


@pytest.fixture(scope="session")
def inventory_company(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        connection.set_schema_to_public()
        # a crashed earlier run may have left the company behind
        stale = Company.objects.filter(slug=_SLUG).first()
        if stale:
            stale.delete(force_drop=True)
        company = create_company(
            name="Inventory Tests Ltd",
            slug=_SLUG,
            email="inventory-tests@example.com",
            phone="+254722000001",
            country="Kenya",
            city="Nairobi",
            address="1 Test Road",
        )
        yield company
        connection.set_schema_to_public()
        company.delete(force_drop=True)  # drops the schema first, then the row


@pytest.fixture
def company(inventory_company, db):
    with tenant_context(inventory_company):
        yield inventory_company


@pytest.fixture
def branch(company):
    return Branch.objects.get(company=company, is_primary=True)


@pytest.fixture
def other_branch(company):
    return create_branch(company=company, name="Other", code="OTHER")


@pytest.fixture
def user(company):
    return create_user(
        email="stock-keeper@example.com",
        first_name="Stock",
        last_name="Keeper",
        password="Str0ng!Passw0rd#2026",
        company=company,
        can_login=True,
        is_active=True,
        is_founder=True,
    )
