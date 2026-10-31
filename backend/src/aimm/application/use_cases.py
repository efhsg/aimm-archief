"""Use-cases: bepalen welke publieke operaties samen slagen of falen.

Ze kennen geen HTTP, CLI of sessie; ze krijgen een contextfactory die bij openen een
`Securities`-API levert binnen één transactie.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager
from uuid import UUID

from aimm.securities.api import Securities
from aimm.securities.contracts import FictitiousSecuritySeed, Security

type OpenSecurities = Callable[[], AbstractContextManager[Securities]]

DEMO_SECURITY = FictitiousSecuritySeed(
    seed_key="aimm-demo",
    company_name="AIMM Demo",
    name="AIMM Demo-aandeel",
    symbol="AIMM-DEMO",
    exchange="DEMO",
    currency="EUR",
)


def list_securities(open_securities: OpenSecurities) -> list[Security]:
    with open_securities() as securities:
        return securities.list_securities()


def get_security(open_securities: OpenSecurities, security_id: UUID) -> Security:
    with open_securities() as securities:
        return securities.get_security(security_id)


def rename_security(open_securities: OpenSecurities, security_id: UUID, name: str) -> Security:
    """Eén transactie; het resultaat komt pas terug na de commit bij het sluiten."""
    with open_securities() as securities:
        return securities.rename_security(security_id, name)


def seed_demo_security(open_securities: OpenSecurities) -> Security:
    """Onderneming, effect en notering in één transactie; herhalen wijzigt niets."""
    with open_securities() as securities:
        return securities.ensure_fictitious_security(DEMO_SECURITY)
