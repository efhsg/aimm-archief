"""Publieke Securities-operaties.

De opslag wordt geïnjecteerd via het interne protocol `_SecuritiesStore`; consumenten
importeren alleen `Securities` en de contracten.
"""

from typing import Protocol
from uuid import UUID, uuid4

from aimm.securities.contracts import (
    SECURITY_NAME_MAX_LENGTH,
    FictitiousSecuritySeed,
    InvalidSecurityNameError,
    Security,
    SecurityNotFoundError,
)


class _SecuritiesStore(Protocol):
    def list_securities(self) -> list[Security]: ...

    def get_security(self, security_id: UUID) -> Security | None: ...

    def find_security_by_seed_key(self, seed_key: str) -> Security | None: ...

    def rename_security(self, security_id: UUID, name: str) -> bool:
        """Zet de naam; False als het effect niet bestaat."""
        ...

    def add_company(self, company_id: UUID, name: str, seed_key: str | None) -> None: ...

    def add_security(
        self, security_id: UUID, company_id: UUID, name: str, *, is_fictitious: bool
    ) -> None: ...

    def add_listing(
        self, listing_id: UUID, security_id: UUID, exchange: str, symbol: str, currency: str
    ) -> None: ...


class Securities:
    def __init__(self, store: _SecuritiesStore) -> None:
        self._store = store

    def list_securities(self) -> list[Security]:
        """Alle effecten, gesorteerd op `id`."""
        return self._store.list_securities()

    def get_security(self, security_id: UUID) -> Security:
        security = self._store.get_security(security_id)
        if security is None:
            raise SecurityNotFoundError(security_id)
        return security

    def rename_security(self, security_id: UUID, name: str) -> Security:
        """Wijzig de weergavenaam; witruimte aan begin en eind telt niet mee.

        Een ongeldige naam schrijft niets. Bevestiging hoort bij de transactie van de
        aanroeper; het resultaat is het effect zoals het na de wijziging is opgeslagen.
        """
        trimmed = name.strip()
        if not 1 <= len(trimmed) <= SECURITY_NAME_MAX_LENGTH:
            raise InvalidSecurityNameError(
                f"De naam moet 1 tot en met {SECURITY_NAME_MAX_LENGTH} tekens zijn"
            )
        if not self._store.rename_security(security_id, trimmed):
            raise SecurityNotFoundError(security_id)
        return self.get_security(security_id)

    def ensure_fictitious_security(self, seed: FictitiousSecuritySeed) -> Security:
        """Maak onderneming, effect en notering aan, tenzij de seedidentiteit al bestaat.

        Een bestaand effect wordt ongewijzigd teruggegeven. Atomiciteit hoort bij de
        transactie van de aanroeper.
        """
        existing = self._store.find_security_by_seed_key(seed.seed_key)
        if existing is not None:
            return existing
        company_id = uuid4()
        security_id = uuid4()
        self._store.add_company(company_id, seed.company_name, seed.seed_key)
        self._store.add_security(security_id, company_id, seed.name, is_fictitious=True)
        self._store.add_listing(uuid4(), security_id, seed.exchange, seed.symbol, seed.currency)
        return self.get_security(security_id)
