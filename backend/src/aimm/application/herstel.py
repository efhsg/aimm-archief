"""Eén tijdgrens en één transactie voor opdrachten uit het vorige API-proces."""

import threading
from datetime import datetime

from aimm.application.use_cases import OpenDossier


class Opstartherstel:
    def __init__(self) -> None:
        self._grens: datetime | None = None
        self._lock = threading.Lock()

    def start(self, now: datetime) -> None:
        with self._lock:
            self._grens = now

    def recover(self, open_dossier: OpenDossier, now: datetime) -> int:
        with self._lock:
            grens = self._grens
            if grens is None:
                return 0
            with open_dossier() as dossier:
                if (
                    dossier.eerste_analyses is None
                    or dossier.marktimports is None
                    or dossier.opdrachten is None
                ):
                    raise ValueError("Opdrachtopslag ontbreekt")
                aantal = (
                    dossier.evidence.interrupt_document_tasks(grens, now)
                    + dossier.eerste_analyses.onderbreek(grens)
                    + dossier.marktimports.onderbreek(grens)
                    + dossier.opdrachten.onderbreek(grens, now)
                )
            # Alleen na de commit vervalt de grens.
            self._grens = None
            return aantal
