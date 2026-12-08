# Design normen per analyse

Bij een verschil gaat de spec voor; [ui.md](../../../.claude/rules/ui.md) gaat voor bij tokens, componenten en
tekst. Het scherm rekent niets uit. Het toont de normen uit de API naast wat Erwin invoert. Dit bouwt voort op
[uitgangspunten per analyse](../.archive/36-uitgangspunten-per-analyse/design.md); wat daar staat en hier niet
genoemd wordt, blijft zoals het is. Canvas: *AIMM — Normen per analyse*
(<https://claude.ai/artifact/9TpQ1GnhDXMVJMnw61XZfE>), vijf artboards; bij verschil gaat dit bestand voor.

Voorbeeldwaarden: Ahold Delhaize, standaard koopnorm q 10,00% · houdgrens 5,00% · verliesbudget 4,00% ·
concentratiegrens 10,00%. `[blokhaken]` markeren een waarde die per toestand verschilt.

## Idee

Normen wijzig je op één manier en gebruik je op één manier:

- **De standaard** wijzig je in *Beheer → Persoonlijke normen*, of vanuit de kaart *Nog geen analyse* met
  **Wijzigen**. Een eerste analyse begint met de standaard.
- **Eigen normen voor één analyse** krijg je via *Nieuwe analyse*: een variant met een reden. Die route bestaat al.
  Er komt geen tweede route bij.

Een opgeslagen analyse houdt haar normen.

## Eerste analyse opstellen

In de kaart *Nog geen analyse* blijft de regel ‘Je persoonlijke normen gelden zoals ingesteld: koopnorm q … ·
houdgrens … · verliesbudget … · concentratiegrens …’. De link naar Beheer wordt een kleine knop **Wijzigen**
(32 px) aan het eind van die regel.

**Wijzigen** vervangt de regel door het blok *Standaardnormen wijzigen*:

1. Tabel *Norm · Nu (%) · Nieuw (%)*. Nu is tekst in mono. Nieuw is een invoerveld, vooraf ingevuld met de
   standaard. Onder Koopnorm q staat ‘nominaal, vóór belasting en kosten’; onder Houdgrens staat ‘leeg zet de
   houdgrens uit’. Naast een afwijkend veld staat ‘gewijzigd’ als gewone tekst. Percentages mogen een komma
   hebben (`inputmode="decimal"`).
2. In tekst 2 staat ‘Geldt voor eerste analyses. Bestaande analyses houden hun normen. Voor eigen normen maak
   je een variant.’
3. **Standaard bewaren** (secundair) en de tekstknop **Annuleren**.

Zolang het blok open is, is **Eerste analyse opstellen** uitgeschakeld, met eronder ‘Bewaar of annuleer eerst
de nieuwe normen.’ Na **Standaard bewaren** komt de regel terug met de nieuwe waarden. Daaronder staat dan
`StatusLine` ‘Standaard bewaard · [tijdstip]’.

Het blok schrijft naar dezelfde API als Beheer (`PUT beslisprofiel`). De eerste analyse leest daarna gewoon het
profiel, net als nu.

## Nieuwe analyse

Het paneel blijft zoals in spec 36, met één toevoeging rechts naast de kop **Persoonlijke normen**:

- De kleine tekstknop **Standaard overnemen** (32 px), met direct onder de kop in tekst 2: ‘Standaard nu: q
  [10%] · houdgrens [5%] · verliesbudget [4%] · concentratiegrens [10%]’. De knop vult de velden *Nieuw* met
  de actuele normen, ook als de houdgrens uit staat.
- Knop en regel staan er alleen als de standaard afwijkt van de normen van nr. [n].

De reden **Waarom deze variant?** blijft verplicht. Vanuit een variant wijzig je de standaard niet.

**Besluit Erwin, 8 dec 2026: een variant legt de normen van de ouder vast.** Een variant is altijd de ouder
plus wat Erwin wijzigt. Een ongewijzigde norm rekent dus met de waarde van nr. [n], ook als de standaard
intussen anders is. Dat geldt ook voor een nieuwe analyse op een ander snapshot. Nu vult `los_op` een
weggelaten norm uit het actuele beslisprofiel (`snapshotvariant.py`); de spec verandert dat. Een vastgelegde
norm houdt de herkomst van de ouder (standaard of eigen met reden). Alleen een gewijzigde norm krijgt de
herkomst eigenaar met de reden van de variant.

## De gekozen analyse

- **Uitkomstzin.** Heeft een norm de herkomst *eigenaar*, dan noemt de zin die norm als ‘de koopnorm van deze
  analyse, [5%]’ (en zo ook voor de houdgrens). Een norm uit de standaard blijft ‘je koopnorm van [10%]’. Dat
  volgt de herkomst die de API levert, niet een vergelijking met de huidige standaard.
- **Ingeklapt ‘Waarom deze uitkomst’.** Onder de scenariotabel staat de tabel *Norm · Waarde (%) · Herkomst*.
  Herkomst is ‘standaard’ of ‘eigen: [reden]’, de reden afgekapt op twee regels.
- Het onderschrift van het kerncijfer Gewogen IRR blijft zoals het is.

## Alle analyses

Er komt een kolom **Normen (q · houdgrens, %)** rechts van IRR, in mono en rechts uitgelijnd, bijvoorbeeld
‘10 · 5’. Zonder houdgrens staat er ‘10 · uit’. Zo is een andere modelzone bij een gelijke IRR te verklaren. Op
de telefoon wordt de regel ‘[nr] · [zone] · [IRR] · normen [q] · [houdgrens]’.

## Fouten

- Een fout in een veld staat direct onder dat veld, met `role="alert"` en `aria-invalid`. Dezelfde teksten als
  in spec 36: ‘Geef een percentage boven 0 en hoogstens 100.’ en ‘De houdgrens mag niet boven de koopnorm van
  [q] liggen.’ Zolang er een fout is, is **Standaard bewaren** uitgeschakeld.
- Lukt het bewaren niet, dan staat er een `alert` in het blok met **Opnieuw proberen**, en het blok blijft open.

## Wat het scherm van de API nodig heeft

- In de analysesamenvatting: koopnorm en houdgrens per analyse.
- In de analyse: de herkomst per norm. Die wordt al opgeslagen (`beslisprofiel` of eigenaar met reden).
- Bewaren loopt via de bestaande profiel- en variantverzoeken.
