# Herstel ontbrekende beleggingen en schuld inclusief leases

Doel en methode volgens [MVP](../../../project/aimm_mvp.md#L568) en [D2](../../../project/aimm_canonical_validatie.md#L575). Een ongekende stand is geen nul. Bruto schuld omvat leases precies één keer. Behoud herkomst, gebruik de bestaande bronvolgorde en wijzig geen oude snapshots.

## Reproductie

In de proefset van 14 december 2026 geeft een ontbrekende SEC-tag bij Nvidia nul in plaats van de beschikbare 51.951 miljoen USD aan beleggingen. Bij Realty Income geeft EODHD op 30 september 2026 een schuldtotaal gelijk aan de twee leningdelen. De afzonderlijke leases van 575,281 miljoen USD ontbreken daarin.

## Acceptatie

Bij afwezigheid van de beleggingstag blijft de volgende bron beschikbaar. Een expliciete nul blijft staan. Tel afzonderlijke leases op wanneer de balansuitsplitsing bewijst dat ze ontbreken. Toon de gebruikte bedragen in de vindplaats. Verwacht voor de genoemde kwartaalbalans 31.964,157 miljoen USD. Controleer ook een al inclusief totaal en een onvolledige uitsplitsing.

sh scripts/verify-proefset-live.sh --acceptatie
