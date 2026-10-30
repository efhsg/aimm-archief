"""Publieke Securities-operaties.

De opslag wordt geïnjecteerd via het interne protocol `_SecuritiesStore`; consumenten
importeren alleen `Securities` en de contracten.
"""

from typing import Protocol
from uuid import UUID, uuid4

from aimm.securities.contracts import FictitiousSecuritySeed, Security, SecurityNotFoundError


class _SecuritiesStore(Protocol):
    def list_securities(self) -> list[Security]: ...

    def get_security(self, security_id: UUID) -> Security | None: ...

    def find_security_by_seed_key(self, seed_key: str) -> Security | None: ...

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
