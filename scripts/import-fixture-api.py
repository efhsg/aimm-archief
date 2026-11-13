"""Uitsluitend de geïsoleerde droge browserproef; geen productieconfiguratie.

Draait in de bestaande testimage, met dezelfde ESEF-fixtures als de integratietests.
"""
import sys

sys.path.insert(0, "/app/tests")

import uvicorn
from test_reporting_identity import AHOLD_LEI
from test_esef_import_integration import FakeRegister, register_filing, revenue

from aimm.application.bootstrap import Runtime, eodhd_client, instrument_search
from aimm.application.config import load_auth_settings, load_eodhd_settings, load_settings
from aimm.application.http import build_app
from aimm.evidence.adapters.esef import EsefSource

fake = FakeRegister()
fake.add(register_filing("23719", "2025-12-28"), revenue("92352000000", "2025-12-28", entity=AHOLD_LEI))


class CountedRegister:
    def __call__(self, url: str) -> tuple[int, bytes]:
        if "724500LEEG00000000X1" in url and "/api/filings" in url:
            print("ESEF fixture leeg register: 1 request, 0 downloads", flush=True)
            return 200, b'{"data":[],"links":{}}'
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
