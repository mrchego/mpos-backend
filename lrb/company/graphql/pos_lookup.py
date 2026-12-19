from typing import List

import strawberry

from lrb.company.selectors.find_companies_for_pos import find_companies_for_pos, pos_app_url
from lrb.core.exceptions import ApplicationError


@strawberry.type
class PosCompanyLookupType:
    name: str
    slug: str
    app_url: str


@strawberry.type
class PosLookupQuery:
    @strawberry.field
    def find_companies_for_pos(self, identifier: str) -> List[PosCompanyLookupType]:
        """Founder email -> the business(es) to open. A malformed or unknown email gets the SAME
        empty answer, so the screen can't be used to test which emails exist beyond that.
        Rate-limited hard (see policies: pos_lookup)."""
        try:
            companies = find_companies_for_pos(identifier=identifier)
        except ApplicationError:
            return []
        return [PosCompanyLookupType(name=c.name, slug=c.slug, app_url=pos_app_url(company=c)) for c in companies]
