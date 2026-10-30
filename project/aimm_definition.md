# AIMM — Definitie en onderbouwing

Dit document beschrijft de productrichting en langetermijnarchitectuur. Voor de
actuele bouwscope en module-indeling geldt het [MVP](aimm_mvp.md); voor de gekozen
technologie de [techstack](aimm_techstack.md). Het
[implementatieplan](aimm_implementation_plan.md) bepaalt de inrichting en acceptatie
van het ontwikkelfundament. De grotere modulekaart hieronder is geen verplichte
implementatielijst voor de MVP.

## 1. Positionering

**AIMM — Equity Intelligence** is een equity-centric investment intelligence platform dat beleggers helpt om:

- aantrekkelijke aandelenkansen te vinden;
- ondernemingen diepgaand en industry-aware te analyseren;
- beleggingsbeslissingen expliciet te onderbouwen;
- eerdere analyses, voorspellingen en beslissingen te bewaren;
- markt- en AI-consensus te vergelijken met de eigen thesis;
- keuzes later aan de werkelijkheid te toetsen;
- daar systematisch van te leren;
- toekomstige analyses en opportunity discovery steeds beter te maken.

AIMM is nadrukkelijk **geen verzameling van losse screeners, dashboards, indicatoren en AI-agents**. Het wordt ontworpen als een **persoonlijk, persistent en continu verbeterend equity intelligence system**.

De productidentiteit is:

> **AIMM**  
> **EQUITY INTELLIGENCE**

AIMM staat intern voor **AI Money Monkey**, maar die uitleg is geen onderdeel van de publieke logopositionering.

---

## 2. Kernidee

De kern van AIMM is niet dat AI een aandeel analyseert.

De kern is dat AIMM door de tijd heen een steeds rijker geheugen opbouwt van:

- feiten;
- analyses;
- aannames;
- investment theses;
- voorspellingen;
- risico's;
- katalysatoren;
- beslissingen;
- marktverwachtingen;
- AI-consensus;
- werkelijke uitkomsten;
- evaluaties;
- persoonlijke beleggingspatronen.

Daarmee ontstaat een systeem dat niet alleen kan beantwoorden:

> Wat vinden we vandaag van dit aandeel?

maar ook:

> Wat wisten we toen?  
> Wat verwachtten we toen?  
> Waarom dachten we dat?  
> Waar week onze visie af van consensus?  
> Wat gebeurde er werkelijk?  
> Waarom hadden we gelijk of ongelijk?  
> Wat moeten we daarvan meenemen naar de volgende beslissing?

---

## 3. Equity-centric, niet equity-only

Aandelen zijn het centrale object in AIMM.

Voor ieder aandeel ontstaat een **persistent investment dossier** waarin alle relevante informatie en reasoning door de tijd heen wordt verbonden.

Daaromheen bestaat context op meerdere niveaus:

```text
World
  ↓
Market
  ↓
Sector
  ↓
Industry
  ↓
Company / Equity
  ↓
Strategy
  ↓
Thesis
  ↓
Decision
  ↓
Outcome
```

AIMM is daarmee equity-centric, maar gebruikt expliciet bredere informatie zoals:

- rente;
- inflatie;
- valuta;
- economische groei;
- grondstofprijzen;
- regelgeving;
- geopolitiek;
- sancties;
- handelspolitiek;
- supply chains;
- industry cycles.

Die informatie is geen los macro-dashboard. AIMM probeert te bepalen:

> Welke externe ontwikkelingen zijn voor deze onderneming materieel, via welk economisch mechanisme werken zij door, en welke scenario's worden daardoor waarschijnlijker of minder waarschijnlijk?

---

## 4. Opportunity Discovery

AIMM moet niet alleen een gekozen aandeel analyseren, maar ook **nieuwe kansen in de markt ontdekken**.

De centrale vraag is niet:

> Welke aandelen zijn goedkoop?

maar:

> **Welke geweldige of verbeterende ondernemingen worden aantrekkelijker gewaardeerd dan hun waarschijnlijke economische ontwikkeling rechtvaardigt?**

Opportunity discovery combineert onder meer:

- bedrijfskwaliteit;
- waardering;
- expected return;
- katalysatoren;
- risico's;
- industry dynamics;
- macro-economische omstandigheden;
- geopolitiek;
- strategie;
- persoonlijke voorkeuren;
- marktverwachtingen;
- AI-consensus.

Een geweldig bedrijf is niet automatisch een goede belegging tegen iedere prijs.

Een goedkoop aandeel is niet automatisch een kans wanneer de onderneming structureel verslechtert.

De fundamentele vraag blijft:

> **Wat is al ingeprijsd, en waar verschilt de waarschijnlijke werkelijkheid daarvan?**

---

## 5. Industry-aware intelligence

AIMM beoordeelt niet ieder aandeel met dezelfde generieke ratio's.

Een memory-semiconductor moet anders worden onderzocht dan:

- een verzekeraar;
- een olieproducent;
- een restaurantketen;
- een SaaS-bedrijf;
- een bank;
- een industriële onderneming.

Voor iedere industrie worden relevante zaken expliciet gemodelleerd:

- business drivers;
- key metrics;
- leading indicators;
- cyclicality;
- capital intensity;
- pricing dynamics;
- relevante waarderingsmethoden;
- belangrijke externe risico's.

Voor memory semiconductors kunnen bijvoorbeeld relevant zijn:

- DRAM pricing;
- NAND pricing;
- ASP;
- inventories;
- utilization;
- bit supply growth;
- HBM capacity;
- capex.

Voor een restaurantbedrijf juist:

- same-store sales;
- transactions;
- average ticket;
- restaurant margins;
- franchise mix;
- unit growth;
- commodity inflation.

De gedachte is:

> **Industry knowledge bepaalt welke feiten relevant zijn; het verandert de feiten zelf niet.**

---

## 6. Strategy-aware intelligence

De gebruiker heeft een standaard beleggingsstijl, maar een aandeel hoeft niet altijd volgens dezelfde strategie te worden beoordeeld.

Bijvoorbeeld:

```text
User default:
Quality Value

Microsoft:
Quality Growth

Micron:
Cyclical

Shell:
Income / Value

Speculatieve positie:
Speculative Growth
```

Dat is belangrijk omdat dezelfde onderneming vanuit verschillende lenzen anders wordt beoordeeld.

Voor Big Tech spelen bijvoorbeeld andere accenten dan voor oil majors.

De strategie bepaalt onder meer:

- welke metrics zwaar wegen;
- welke risico's dominant zijn;
- welke waarderingsmethoden passend zijn;
- welke horizon relevant is;
- welke evidence doorslaggevend is;
- welke besliscriteria gelden.

Maar:

> **Strategieën veranderen de feiten niet.**

De architectuur moet daarom scherp onderscheid houden tussen:

```text
Evidence
→ Interpretation
→ Thesis
→ Decision
```

---

## 7. Persistent Investment Dossier

Voor ieder aandeel bouwt AIMM een doorlopend dossier op.

Daarin worden onder andere vastgelegd:

- historische en actuele marktdata;
- financiële resultaten;
- branche-specifieke indicatoren;
- fundamentele analyses;
- technische analyses;
- waarderingen;
- risico's;
- katalysatoren;
- claims;
- hypotheses;
- scenario's;
- forecasts;
- investment theses;
- recommendations;
- beslissingen;
- latere evaluations.

Een analyse is dus geen tijdelijke AI-conversatie, maar onderdeel van een groeiende knowledge base.

---

## 8. Audit Trail of Investment Reasoning

Een centrale differentiator van AIMM is de **audit trail of investment reasoning**.

Voor iedere relevante analyse of recommendation wordt vastgelegd:

- welke informatie beschikbaar was;
- welke evidence werd gebruikt;
- welke aannames werden gemaakt;
- welke hypotheses golden;
- welke risico's werden gezien;
- welke voorspellingen werden gedaan;
- welke confidence werd toegekend;
- welke strategie werd gebruikt;
- waarom uiteindelijk werd gekocht, verkocht, gehouden of niets gedaan.

Nieuwe informatie overschrijft de oude reasoning niet.

Daardoor kan AIMM later onderscheid maken tussen bijvoorbeeld:

### Thesis correct, beslissing correct
De analyse voorspelde de juiste economische ontwikkeling en de beslissing werkte.

### Thesis correct, beslissing slecht
De onderneming ontwikkelde zich zoals verwacht, maar er werd bijvoorbeeld te veel betaald.

### Thesis fout, beslissing winstgevend
Er werd geld verdiend, maar om een andere reden dan voorzien.

### Thesis correct, timing fout
De analyse was inhoudelijk goed, maar de entry was te vroeg.

### Thesis fout, beslissing verliesgevend
Werkelijk analytisch falen.

Dit is veel waardevoller dan alleen win/loss meten.

---

## 9. Recursive Improvement Loop

AIMM moet analyses en aanbevelingen later expliciet toetsen aan de werkelijkheid.

De kerncyclus is:

```text
Evidence
  ↓
Reasoning
  ↓
Forecast
  ↓
Decision
  ↓
Outcome
  ↓
Evaluation
  ↓
Learning
  ↓
Better Reasoning
```

Voorbeelden van wat AIMM later kan toetsen:

- omzetgroei;
- marges;
- kasstromen;
- gross margin;
- leading indicators;
- katalysatoren;
- risico's;
- waardering;
- koersontwikkeling;
- benchmark-relative performance;
- timing;
- confidence calibration.

Een stijgende koers betekent daarbij niet automatisch dat de analyse goed was.

AIMM moet kunnen bepalen:

> Was de oorspronkelijke thesis correct?  
> Was de waardering juist?  
> Was de timing goed?  
> Was het resultaat toeval?  
> Was het resultaat beter dan een relevante benchmark?  
> Welke assumptions waren onjuist?

---

## 10. Recursive learning is geen zelfmodificerend AI-systeem

De recursive loop betekent nadrukkelijk niet:

> AI herschrijft zichzelf na iedere uitkomst.

Dat zou moeilijk controleerbaar zijn en snel tot overfitting leiden.

De learning loop moet expliciet en meetbaar werken.

Voorbeelden:

### Forecast calibration

Als AIMM honderd gebeurtenissen voorspelt met 70% confidence, moet later worden gemeten hoe vaak die werkelijk uitkwamen.

### Factor effectiveness

Welke signals hadden binnen een industrie werkelijk voorspellende waarde?

Bijvoorbeeld:

```text
ASP acceleration → sterk
inventory trend   → sterk
management tone   → middel
RSI               → zwak
```

### Strategy effectiveness

Welke strategie werkte:

- voor welke soorten ondernemingen;
- in welke industries;
- onder welke marktomstandigheden;
- voor welke gebruiker?

### Regime awareness

Historische patronen zijn niet altijd universeel.

Daarom moet AIMM rekening kunnen houden met:

- rente-regime;
- inflatie-regime;
- marktvolatiliteit;
- waarderingsregime;
- industry cycle;
- liquidity regime.

---

## 11. Geen overfitting

AIMM moet expliciet onderscheid maken tussen:

**Observation**  
Dit gebeurde.

**Pattern**  
Dit gebeurde meerdere keren.

**Hypothesis**  
Misschien bestaat er een structurele relatie.

**Validated signal**  
Er is voldoende bewijs dat de relatie reproduceerbaar is.

Drie succesvolle beslissingen mogen dus niet automatisch leiden tot:

> Dit is een bewezen strategie.

Belangrijke factoren zijn:

- sample size;
- statistical significance;
- regime dependence;
- recency;
- confounding factors;
- counterfactuals.

---

## 12. Counterfactuals

Een goede evaluatie vraagt ook:

> Wat zou er zijn gebeurd als we niets hadden gedaan?

Bijvoorbeeld:

```text
ASML +12%
MSCI World +25%
```

Dan was de beslissing misschien winstgevend maar niet aantrekkelijk.

Ook kan een aandeel eerst 20% dalen en daarna 35% stijgen.

Dat kan leiden tot:

> Thesis goed, entry timing slecht.

Counterfactuals en benchmarkvergelijking zijn daarom onderdeel van de evaluation layer.

---

## 13. Vier geheugens

De productarchitectuur krijgt verschillende vormen van memory.

### Equity Memory

Wat hebben we over dit specifieke aandeel geleerd?

### Industry Memory

Welke drivers en indicators blijken binnen deze industrie werkelijk relevant?

### Investor Memory

Hoe neemt deze gebruiker beslissingen en waar liggen terugkerende sterke en zwakke punten?

### Market Belief Memory

Wat geloofden markt, analisten en AI-systemen op een bepaald moment?

Deze geheugens versterken elkaar.

Bij iedere nieuwe analyse kan AIMM relevante context ophalen uit alle vier.

---

## 14. Personal Investment Intelligence

AIMM moet niet alleen leren over ondernemingen, maar ook over de belegger.

Voorbeelden van patronen:

- goede stock selection, maar structureel te vroege entries;
- sterk in quality compounders;
- zwak in distressed turnarounds;
- goed in semiconductor cycles;
- te optimistisch over speculative growth;
- onderschatting van dilution;
- te weinig waarderingsdiscipline bij groeiaandelen;
- bovengemiddeld goede contrarian theses wanneer business quality intact blijft.

AIMM kan vervolgens toekomstige analyses contextualiseren.

Bijvoorbeeld:

> Dit aandeel voldoet fundamenteel aan jouw criteria, maar in vergelijkbare cyclische situaties kocht je historisch te vroeg.

Of:

> Deze contrarian quality setup lijkt op situaties waarin jouw reasoning eerder sterk bleek.

Het doel is niet de gebruiker in een filterbubbel te houden, maar eerdere ervaring expliciet beschikbaar te maken.

---

## 15. AI Consensus Intelligence

AI zal steeds vaker worden gebruikt in investment research.

Wanneer steeds meer beleggers:

- dezelfde frontier-modellen gebruiken;
- dezelfde publieke bronnen lezen;
- vergelijkbare prompts stellen;
- dezelfde kwartaalresultaten samenvatten;

zal een groot deel van de standaardanalyse convergeren.

Daarom wordt het steeds minder onderscheidend om alleen:

- jaarverslagen samen te vatten;
- earnings calls te analyseren;
- generieke bull/bear-lijsten te produceren;
- bekende risico's te noemen.

AIMM gebruikt dit juist als informatiebron.

De centrale vragen worden:

> **Wat verwacht de markt?**

> **Wat zullen generieke AI-systemen waarschijnlijk concluderen?**

> **Waar wijkt AIMM of de gebruiker daarvan af?**

> **Waarom?**

---

## 16. AI Consensus Map

AIMM kan meerdere modellen dezelfde point-in-time informatie onafhankelijk laten beoordelen.

Daaruit ontstaat een **AI Consensus Map**.

Bijvoorbeeld:

| Onderwerp | Consensus |
|---|---|
| Competitive moat | zeer sterk |
| Revenue growth | positief |
| Margin outlook | positief |
| Valuation | duur |
| China risk | hoog |
| AI capex ROI | onzeker |

Het doel is niet meerderheidsstemmen.

Het doel is:

> **Convergentie en betekenisvolle afwijkingen zichtbaar maken.**

---

## 17. Variant Perception

Een goede belegging vereist niet alleen dat een analyse klopt.

Vaak moet de analyse ook verschillen van wat al in de prijs is verwerkt.

Daarom stelt AIMM expliciet de vraag:

> **Waar verschilt onze inschatting materieel van wat markt en generieke AI-systemen geloven?**

En vervolgens:

> Welk bewijs ondersteunt dat verschil?

> Wat moet waar blijken voordat onze afwijkende visie waarde oplevert?

Deze **variant perception** wordt een expliciet onderdeel van het investment dossier.

---

## 18. Disagreement Engine

AIMM kan voor belangrijke onderwerpen concurrerende hypotheses vastleggen.

Bijvoorbeeld:

```text
Bull
Base
Bear
```

Per hypothese:

```text
Claim
Evidence for
Evidence against
Missing evidence
Probability
What would falsify this?
```

Daarmee wordt disagreement gestructureerd.

Belangrijk uitgangspunt:

> **Agreement is not necessarily confidence. Sometimes disagreement contains the information.**

Sterke consensus kan juist betekenen dat alleen het evidente wordt gezien.

---

## 19. AI Consensus versus Market Reaction

AIMM kan fundamentele informatie, AI-sentiment en marktgedrag combineren.

Bijvoorbeeld:

```text
Earnings:
sterk

AI sentiment:
zeer positief

Price reaction:
-8%
```

Dat kan erop wijzen dat:

- het goede nieuws al was ingeprijsd;
- de markt nog hogere verwachtingen had;
- andere risico's belangrijker werden;
- positionering extreem was.

Daarmee ontstaat een nieuwe analysetrap:

```text
Fundamental Surprise
vs
Consensus Expectation
vs
AI Sentiment
vs
Price Reaction
```

---

## 20. History of Beliefs

Dit kan op termijn een van de sterkste assets van AIMM worden.

Traditionele financiële databases bewaren vooral:

> **What happened?**

AIMM kan bewaren:

> **What was known?**  
> **What was expected?**  
> **What did the market believe?**  
> **What did analysts believe?**  
> **What did AI believe?**  
> **What did AIMM believe?**  
> **What did the user believe?**  
> **What actually happened?**  
> **Why were we right or wrong?**

Point-in-time belief snapshots kunnen bijvoorbeeld bevatten:

```text
Market expected revenue growth
Analyst consensus
Generic AI sentiment
AIMM forecast
User thesis
Valuation
Confidence
```

Na jaren ontstaat niet alleen een history of markets, maar een:

> **history of expectations and reasoning**

---

## 21. Outside-in en Inside-out

AIMM kent twee complementaire bewegingen.

### Outside-in — Opportunity Discovery

```text
World
  ↓
Market
  ↓
Industry
  ↓
Companies
  ↓
Consensus
  ↓
Opportunity
  ↓
Analysis
```

Vraag:

> Welke ondernemingen verdienen nu aandacht, en waar lijkt de markt mogelijk iets verkeerd in te schatten?

### Inside-out — Investment Reasoning

```text
Company
  ↓
Evidence
  ↓
Market Beliefs
  ↓
AI Consensus
  ↓
Variant Perception
  ↓
Thesis
  ↓
Forecast
  ↓
Decision
  ↓
Outcome
  ↓
Learning
```

Vraag:

> Is deze onderneming werkelijk aantrekkelijk, waarin verschilt onze overtuiging van consensus, en wat kunnen we later van de beslissing leren?

Samen:

```text
Find
→ Compare Beliefs
→ Reason
→ Decide
→ Observe
→ Evaluate
→ Learn
→ Find Better
```

---

## 22. Thesis-aware opportunity alerts

AIMM moet verder gaan dan price alerts.

Bijvoorbeeld:

> De koers is 25% gedaald, maar de oorspronkelijke thesis is grotendeels intact. De margin of safety is verbeterd.

Of:

> Het aandeel is goedkoper geworden, maar twee kernassumptions uit de oorspronkelijke thesis zijn inmiddels verslechterd.

Of:

> De marktconsensus is sterk negatiever geworden, terwijl de leading indicators die onze oorspronkelijke thesis ondersteunden nog niet zijn verslechterd.

Dat leidt tot:

> **thesis-aware en consensus-aware opportunity alerts**

---

## 23. Eén consistente feitenbasis

Onder alle intelligence ligt één consistente feitenbasis.

AIMM verzamelt data uit meerdere bronnen, normaliseert deze en bewaart waar mogelijk de point-in-time context.

Belangrijk is niet alleen:

```text
period_end
```

maar ook:

```text
published_at
available_at
retrieved_at
superseded_at
```

AIMM moet later kunnen beantwoorden:

> Wat konden we op datum X werkelijk weten?

---

## 24. Deterministische software versus AI

AIMM gebruikt deterministische software voor zaken die reproduceerbaar kunnen zijn.

Bijvoorbeeld:

- financiële berekeningen;
- ratios;
- technische indicators;
- DCF;
- scenario calculations;
- currency conversion;
- growth calculations;
- historical comparisons.

AI wordt vooral gebruikt voor:

- interpretatie;
- synthese;
- contextualisering;
- hypothesevorming;
- falsificatie;
- vergelijking;
- argumentatie;
- dialoog;
- scenario reasoning.

Principe:

> **Gebruik AI waar beslisruimte en interpretatie waarde toevoegen; gebruik voorspelbare software waar voorspelbaarheid mogelijk is.**

---

## 25. Wat de moat niet is

De moat van AIMM is nadrukkelijk niet:

- toegang tot een frontier-model;
- goede prompts;
- meerdere AI-agents;
- fundamentele analyse;
- technische analyse;
- een mooie chatinterface;
- dezelfde openbare marktdata als concurrenten;
- earnings calls laten samenvatten;
- bull/base/bear laten genereren.

Vrijwel al deze features zijn relatief eenvoudig te kopiëren.

---

## 26. Potentiële moat

De verdedigbare waarde ontstaat door tijd en gebruik.

AIMM bouwt een proprietary geschiedenis op van:

- point-in-time evidence;
- industry knowledge;
- forecasts;
- investment reasoning;
- recommendations;
- decisions;
- actual outcomes;
- evaluations;
- market expectations;
- AI consensus;
- variant perceptions;
- user-specific decision patterns.

Een concurrent kan de software kopiëren.

Maar hij kan niet zomaar meerdere jaren aan:

> **evidence + beliefs + reasoning + decisions + outcomes**

reconstrueren.

Daarom is de belangrijkste moat-hypothese:

> **AIMM bouwt door gebruik een proprietary history of evidence, beliefs, forecasts, investment reasoning, decisions and outcomes op — op equity-, industry-, market- en investor-niveau — en gebruikt die dataset om toekomstige opportunities en beslissingen aantoonbaar beter te beoordelen.**

De fundamentele toets is:

> **Wordt AIMM na drie jaar beter doordat het drie jaar oud is?**

Als het antwoord ja is, ontstaat een echte compounding moat.

---

## 27. Modulaire architectuur

AIMM wordt opgebouwd als een **modular monolith**.

De centrale architectuurregel is:

> **A module owns its data, exposes behavior through contracts, and knows nothing about the internals of another module.**

Dat betekent:

- iedere module bezit zijn eigen data;
- geen cross-module databasequeries;
- geen directe afhankelijkheid van interne ORM-modellen;
- communicatie via expliciete contracts;
- implementaties moeten vervangbaar blijven;
- modules mogen later kunnen worden afgesplitst naar services zonder domeinherontwerp.

De applicatie kan fysiek één database gebruiken, maar logisch bijvoorbeeld:

```text
securities.*
acquisition.*
evidence.*
analytics.*
industry.*
world.*
market_beliefs.*
strategy.*
equity_intelligence.*
investor_intelligence.*
portfolio.*
evaluation.*
opportunity.*
```

---

## 28. Hoofdmodules

De beoogde langetermijnmodule-indeling is:

| # | Module | Verantwoordelijkheid |
|---|---|---|
| 1 | Securities | Canonieke identiteit van onderneming en verhandelbaar effect |
| 2 | Data Acquisition | Ophalen van informatie uit externe bronnen |
| 3 | Evidence | Canonieke point-in-time feitelijke waarnemingen |
| 4 | Analytics | Deterministische financiële en technische berekeningen |
| 5 | Industry Intelligence | Industry-model, drivers, metrics en leading indicators |
| 6 | World Intelligence | Macro, rente, inflatie, geopolitiek en regulering |
| 7 | Market Beliefs | Marktverwachtingen, analistenconsensus en AI Consensus Intelligence |
| 8 | Strategy | Investment strategies en strategy lenses |
| 9 | Equity Intelligence | Claims, hypotheses, theses, risico's, katalysatoren en forecasts |
| 10 | Investor Intelligence | Voorkeuren en learned characteristics van de belegger |
| 11 | Decision & Portfolio | Beslissingen, posities en portfolio-context |
| 12 | Evaluation & Learning | Outcome-evaluatie en recursive improvement |
| 13 | Opportunity Discovery | Zoeken, vergelijken en rangschikken van kansen |
| 14 | Application | Use-case orchestration |
| 15 | Presentation | UI, API en conversationele interactie |

AI is bewust **geen zelfstandige domeinmodule**.

LLM's zijn infrastructuurproviders die domeinmodules kunnen gebruiken.

---

## 29. Ontwikkelvolgorde

### Fase 1 — Truth

```text
Securities
Data Acquisition
Evidence
Analytics
```

Doel:

> Kunnen we betrouwbare en reproduceerbare point-in-time informatie produceren?

### Fase 2 — Understanding

```text
Industry Intelligence
Equity Intelligence
```

Doel:

> Kunnen we vanuit evidence een gestructureerde, industry-aware investment thesis vormen?

### Fase 3 — Memory

```text
Forecasts
Recommendations
Decisions
Immutable reasoning history
```

Doel:

> Kunnen we exact reconstrueren wat AIMM op datum X dacht en waarom?

### Fase 4 — Discovery

```text
Strategy
World Intelligence
Opportunity Discovery
```

Doel:

> Kunnen we systematisch interessante aandelen ontdekken?

### Fase 5 — Beliefs

```text
Market Expectations
Analyst Consensus
AI Consensus
Variant Perception
```

Doel:

> Weten we waarin onze verwachtingen afwijken van die van anderen?

### Fase 6 — Learning

```text
Outcome
Evaluation
Calibration
Recursive Improvement
```

Doel:

> Worden toekomstige analyses aantoonbaar beter door eerdere analyses?

### Fase 7 — Personal Intelligence

```text
Investor patterns
Strengths
Weaknesses
Strategy effectiveness
```

Doel:

> Wordt AIMM aantoonbaar waardevoller voor een specifieke gebruiker naarmate deze het langer gebruikt?

---

## 30. Eerste vertical slice

De eerste betekenisvolle end-to-end slice wordt bewust klein.

Bijvoorbeeld Micron:

```text
Micron Technology
        │
        ▼
Security resolution
        │
        ▼
Financial data acquisition
        │
        ▼
Point-in-time evidence
        │
        ▼
Deterministic analytics
        │
        ▼
Memory-semiconductor model
        │
        ▼
Investment thesis
        │
        ▼
Forecast + recommendation
        │
        ▼
Persistent reasoning snapshot
```

Doel:

> Kunnen we een betrouwbare point-in-time investment memory opbouwen voor één aandeel, één industry en één strategie?

Pas daarna worden discovery, AI consensus en personal learning breder toegevoegd.

---

## 31. Productfilosofie

AIMM moet niet worden ontworpen als:

> **Ask AI what to buy.**

Maar als:

> **Understand what is known, what is expected, where the evidence differs from consensus, make the reasoning explicit, and learn from the outcome.**

Of compacter:

> **Find → Reason → Decide → Observe → Learn → Find Better**

---

## 32. Definitie in één zin

> **AIMM is een persoonlijk en continu verbeterend equity intelligence system dat aandelenkansen ontdekt, per onderneming een point-in-time investment memory opbouwt van evidence, verwachtingen, reasoning en beslissingen, markt- en AI-consensus vergelijkt met afwijkende hypotheses en de uitkomsten systematisch gebruikt om toekomstige opportunities en beslissingen steeds beter te beoordelen.**
