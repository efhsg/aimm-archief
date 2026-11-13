"""Uitsluitend de geïsoleerde droge browserproef; geen productieconfiguratie.

Draait in de bestaande testimage, met dezelfde ESEF-fixtures als de integratietests.
"""
import sys
from urllib.parse import urlsplit

sys.path.insert(0, "/app/tests")

import uvicorn
from test_reporting_identity import AHOLD_LEI
from test_esef_import_integration import FakeRegister, register_filing, revenue

from aimm.application.bootstrap import Runtime, eodhd_client, instrument_search
from aimm.application.config import load_auth_settings, load_eodhd_settings, load_settings
from aimm.application.http import build_app
from aimm.evidence.adapters.esef import EsefSource

# Drie boekjaren, zodat de kalendertabel een reeks met een middelste periode heeft.
fake = FakeRegister()
for source_id, end, value in [
    ("23717", "2023-12-31", "88000000000"),
    ("23718", "2024-12-29", "89000000000"),
    ("23719", "2025-12-28", "92352000000"),
]:
    fake.add(register_filing(source_id, end), revenue(value, end, entity=AHOLD_LEI))

# Een tweede onderneming met een eigen kalender voor de bevestigingsreeks met foutinjectie.
KALENDER_LEI = "724500KLDR00000000X1"
kalender = FakeRegister()
for source_id, end in [("31001", "2023-12-31"), ("31002", "2024-12-29"), ("31003", "2025-12-28")]:
    kalender.add(register_filing(source_id, end), revenue("1000000000", end, entity=KALENDER_LEI))


class CountedRegister:
    def __call__(self, url: str) -> tuple[int, bytes]:
        if "724500LEEG00000000X1" in url and "/api/filings" in url:
            print("ESEF fixture leeg register: 1 request, 0 downloads", flush=True)
            return 200, b'{"data":[],"links":{}}'
        if KALENDER_LEI in url or urlsplit(url).path in kalender.downloads:
            return kalender(url)
        result = fake(url)
        print(f"ESEF fixture requests={len(fake.urls)} downloads={fake.downloaded}", flush=True)
        return result


settings = load_eodhd_settings()
runtime = Runtime(
    load_settings(),
    importer=eodhd_client(settings),
    search=instrument_search(settings),
    reporting=EsefSource(CountedRegister(), "http://gleif.test/api/v1", "http://filings.test"),
)
uvicorn.run(build_app(runtime, load_auth_settings()), host="0.0.0.0", port=8000, access_log=False)
