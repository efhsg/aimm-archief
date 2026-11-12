"""Identiteitsregels gelden vóór enige opslagactie, ook buiten HTTP."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest

from aimm.securities.adapters.postgres import PostgresSecuritiesStore
from aimm.securities.api import Securities
from aimm.securities.contracts import (
    SHARE_CLASSES,
    CreateSecurity,
    DuplicateIdentityError,
    InvalidIdentityError,
    ListingInput,
    ProviderIdentifierInput,
)

# Handmatig samengestelde voorbeelden, geen payload van een leverancier.
AHOLD = CreateSecurity(
    company_name="Koninklijke Ahold Delhaize N.V.",
    name="Ahold Delhaize",
    isin="NL0011794037",
    share_class="Gewoon",
    listings=(
        ListingInput(
            "XAMS",
            "AD",
            "EUR",
            Decimal(1),
            (ProviderIdentifierInput("voorbeeld", "AD.AS", date(2026, 1, 1)),),
        ),
        ListingInput("XBRU", "AD", "EUR", Decimal(1)),
    ),
)
ASML = CreateSecurity(
    company_name="ASML Holding N.V.",
    name="ASML",
    isin="NL0010273215",
    share_class="Gewoon",
    listings=(ListingInput("XAMS", "ASML", "EUR", Decimal(1)),),
)


@pytest.mark.parametrize(
    "identity, message",
    [
        (replace(AHOLD, isin="NL0011794038"), "controlecijfer"),
        (replace(AHOLD, isin="geen-isin"), "ISIN"),
        (replace(AHOLD, listings=()), "notering"),
        (replace(AHOLD, listings=(replace(AHOLD.listings[0], currency="ZZZ"),)), "ISO 4217"),
        (replace(AHOLD, listings=(replace(AHOLD.listings[0], currency="GBX"),)), "ISO 4217"),
        (
            replace(AHOLD, listings=(replace(AHOLD.listings[0], quote_unit=Decimal("NaN")),)),
            "Koerseenheid",
        ),
        (
            replace(AHOLD, listings=(replace(AHOLD.listings[0], quote_unit=Decimal(0)),)),
            "Koerseenheid",
        ),
        (
            replace(
                AHOLD,
                listings=(
                    replace(
                        AHOLD.listings[0],
                        provider_identifiers=(
                            ProviderIdentifierInput(
                                "voorbeeld", "AD.AS", date(2026, 2, 1), date(2026, 1, 1)
                            ),
                        ),
                    ),
                ),
            ),
            "Geldigheid",
        ),
        (replace(AHOLD, company_name="  "), "Onderneming"),
        (replace(AHOLD, company_name="A\x7fB"), "stuurtekens"),
        (replace(AHOLD, company_name="A\x80B"), "stuurtekens"),
        (replace(AHOLD, share_class="Gewone aandelen"), "Aandelenklasse"),
        (replace(AHOLD, share_class="gewoon"), "Aandelenklasse"),
        (replace(AHOLD, share_class=""), "Aandelenklasse"),
    ],
)
def test_invalid_identity_never_reaches_store(identity: CreateSecurity, message: str) -> None:
    store = Mock(spec=PostgresSecuritiesStore)
    with pytest.raises(InvalidIdentityError, match=message):
        Securities(store).create_security(identity)
    assert store.mock_calls == []


def test_repeated_provider_code_in_request_never_reaches_store() -> None:
    store = Mock(spec=PostgresSecuritiesStore)
    request = replace(
        AHOLD,
        listings=(
            AHOLD.listings[0],
            replace(
                AHOLD.listings[1],
                provider_identifiers=AHOLD.listings[0].provider_identifiers,
            ),
        ),
    )
    with pytest.raises(DuplicateIdentityError, match="leverancier en code"):
        Securities(store).create_security(request)
    assert store.mock_calls == []


@pytest.mark.parametrize("share_class", SHARE_CLASSES)
def test_each_share_class_choice_is_stored(share_class: str) -> None:
    store = Mock(spec=PostgresSecuritiesStore)
    store.identity_exists.return_value = False
    store.listing_exists.return_value = False
    store.provider_identifier_exists.return_value = False
    Securities(store).create_security(replace(ASML, share_class=f" {share_class} "))
    assert store.add_security.call_args.kwargs["share_class"] == share_class


def _with_identifiers(
    first: tuple[ProviderIdentifierInput, ...], second: tuple[ProviderIdentifierInput, ...]
) -> CreateSecurity:
    return replace(
        AHOLD,
        listings=(
            replace(AHOLD.listings[0], provider_identifiers=first),
            replace(AHOLD.listings[1], provider_identifiers=second),
        ),
    )


_AS = ProviderIdentifierInput("eodhd", "AD.AS", date(2026, 1, 1))
_BR = ProviderIdentifierInput("eodhd", "AD.BR", date(2026, 1, 1))


@pytest.mark.parametrize(
    "request_",
    [_with_identifiers((_AS,), (_BR,)), _with_identifiers((_AS, _BR), ())],
    ids=["two-listings", "one-listing"],
)
def test_overlapping_provider_in_request_never_reaches_store(request_: CreateSecurity) -> None:
    store = Mock(spec=PostgresSecuritiesStore)
    with pytest.raises(DuplicateIdentityError, match="invoer"):
        Securities(store).create_security(request_)
    assert store.mock_calls == []


def test_adjacent_periods_of_one_provider_are_stored() -> None:
    store = Mock(spec=PostgresSecuritiesStore)
    store.identity_exists.return_value = False
    store.listing_exists.return_value = False
    store.provider_identifier_exists.return_value = False
    ended = replace(_AS, valid_until=date(2026, 6, 30))
    following = replace(_BR, valid_from=date(2026, 7, 1))
    Securities(store).create_security(_with_identifiers((ended,), (following,)))
    stored = [call.args[2] for call in store.add_provider_identifier.call_args_list]
    assert stored == [ended, following]
