"""Use-cases: bepalen welke publieke operaties samen slagen of falen.

Ze kennen geen HTTP, CLI of sessie; ze krijgen een contextfactory die bij openen een
publieke module-API (`Securities`, `Backups`) levert binnen één transactie.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager
from uuid import UUID

from aimm.backups.api import Backups
from aimm.backups.contracts import BackupJob, BackupOverview
from aimm.securities.api import Securities
from aimm.securities.contracts import CreateSecurity, FictitiousSecuritySeed, Security

type OpenSecurities = Callable[[], AbstractContextManager[Securities]]
type OpenBackups = Callable[[], AbstractContextManager[Backups]]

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


def backup_overview(open_backups: OpenBackups) -> BackupOverview:
    with open_backups() as backups:
        return backups.overview()


def request_backup(open_backups: OpenBackups) -> BackupJob:
    """Legt de aanvraag vast; de back-updienst voert hem daarna uit."""
    with open_backups() as backups:
        return backups.request_backup()


def request_restore(open_backups: OpenBackups, name: str) -> BackupJob:
    """Legt de herstelaanvraag vast; de dienst maakt eerst een back-up van de huidige stand."""
    with open_backups() as backups:
        return backups.request_restore(name)


def create_security(open_securities: OpenSecurities, request: CreateSecurity) -> Security:
    with open_securities() as securities:
        return securities.create_security(request)
