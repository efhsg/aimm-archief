# Rol Verbeteren

**Feature-slug:** rol-verbeteren

## 1. Doel en context

**Kernbericht:** De eigenaar verbetert één bestaande rol en keurt het volledige voorstel goed vóór opslag. Leg de spec vast in het PromptManager-project en start daar de implementatielus.

**Vereiste kwaliteit** — Bewaar tekst en opmaak exact zoals goedgekeurd.

## 2. Actoren

| Actor | Verantwoordelijkheid |
|---|---|
| Eigenaar | Kiest één rol en beoordeelt het voorstel. |
| PromptManager | Controleert de toegang en slaat de goedgekeurde tekst op. |

## 3. Scope

### In scope

Het **geconfigureerde beheerproject** ontsluit eigen gebruikersrollen en eigen projectrollen binnen bestaande privacygrenzen van bron- en doelproject. Elders zijn alleen eigen rollen uit het actieve project toegankelijk.

### Buiten deze opdracht

Rollen aanmaken, rolbestanden migreren, meerdere rollen tegelijk wijzigen, gedelegeerde toegang, AIMM en `role/manage` aanpassen.

## 4. Happy path

### Resultaat

1. De eigenaar kiest één rol op naam en onderscheidende catalogusaanduiding (met projectnaam of ‘gebruikersrol’). De template leest roltekst, opmaak en revisie volledig uit de database en volgt haar kwaliteitschecklist. Instructies voor rolbestanden vervallen.
2. De server toetst toegang bij selectie, lezen, klaarzetten en opslaan vanuit de uitvoeringscontext.
3. De preview herhaalt naam en catalogusaanduiding en toont de volledige aangepaste tekst met opmaak. **Goedkeuren** bewaart precies dit voorstel.

## 5. Edge cases

| Situatie | Uitkomst |
|---|---|
| Rol buiten scope. | De server weigert toegang. |
| Voorstel blijft open of wordt afgewezen. | Roltekst en revisie blijven gelijk. |
| De rol wijzigt na het klaarzetten. | Behoud en lees de nieuwere roltekst, licht de wijziging toe en zet een bijgewerkt voorstel klaar voor nieuwe goedkeuring. |

## 6. Acceptatiecriteria

### Meetbare acceptatie

- AC-rol-verbeteren1 — Toon voorstellen en bewaar ze na goedkeuring voor een gebruikersrol en rollen uit twee projecten vanuit het beheerproject en voor een eigen projectrol vanuit een regulier project.
- AC-rol-verbeteren2 — Toets per grens in §3 dat de rolkeuze alleen toegestane rollen toont en de server lezen, klaarzetten en opslaan daarbuiten weigert zonder rolgegevens, ook bij expliciete ID’s.
- AC-rol-verbeteren3 — Herlezen na goedkeuring levert exact de voorgestelde tekst en opmaak op. De uitvoerder vergelijkt rol-ID, labels en templateselecties vóór en na opslag van een gekoppelde proefrol. Zonder goedkeuring blijven roltekst en revisie gelijk. De server weigert opslag van voorstel B voor een andere toegestane rol met akkoord voor A. Beide rollen blijven ongewijzigd.
- AC-rol-verbeteren4 — Bij een wijziging tussen klaarzetten en goedkeuren blokkeert de server opslag van het eerdere voorstel. Het bijgewerkte voorstel vereist nieuwe goedkeuring.

De uitvoerder toont de serverweigeringen aan.

### Beoordeelbare acceptatie

Vóór goedkeuring herkent de eigenaar de doelrol en beoordeelt de volledige opgemaakte tekst. Het voorstel verhelpt een aangewezen probleem en behoudt de opdracht van de rol. Bij conflict is de tussentijdse wijziging zichtbaar.

### Acceptatietest eigenaar

Onderscheid in previews gelijknamige rollen uit twee gelijknamige projecten. Beoordeel één verbetering en vergelijk na goedkeuring de opgeslagen tekst en opmaak met de volledige preview.

## 7. Impact op bestaande flows en data

### Beschermde invarianten

- Breid `project-role/read` en `project-role/update` uit voor roltekst en voorstelgoedkeuring. Tekstwijzigingen behouden rolidentiteit, labels en templateselecties.
- De server weigert ID’s buiten scope en bindt goedkeuring aan het getoonde voorstel, de doelrol en de revisie.
