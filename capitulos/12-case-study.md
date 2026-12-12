---
title: "Capítulo 12. Case study: Tracing Latin American science in FAO flagship reports, 2020–2025"
short_title: "12. Case study (English)"
---

*A two-page technical brief produced with the notebooks of this book (chapters 1–8). All figures are reproducible from open data.*

## Question and scope

To what extent does research on food security, food systems and agricultural innovation co-authored in Latin America reach FAO's flagship reports, and which pieces of evidence can be credibly linked to their content? The study covers articles from 2015 to 2024 with at least one author affiliated in Colombia, Brazil, Mexico, Argentina, Chile or Peru (4,650 unique articles in OpenAlex). It also covers 24 FAO flagship reports published between 2020 and 2025: SOFI, SOFA, SOFO, SOFIA, SOCO and SOLAW.

## Data and coverage

| Source | Use | Coverage note |
|---|---|---|
| OpenAlex (CC0) | research corpus, citations, normalised impact | English-language query: Spanish- and Portuguese-only abstracts are under-represented; 17.7 % of records lack an abstract |
| FAO flagship reports (PDF) | references extracted from full text, matched to OpenAlex | only references **with a DOI** are captured; 95 % of extracted DOIs (1,782 of 1,876) matched |
| OpenAlex citing works | reports and policy-organisation documents (FAO, World Bank, IFPRI, OECD) citing the corpus | proxy for Overton-type policy citations |
| Wikipedia API | societal attention (top-100 cited articles) | one altmetric source among many |

## Key findings

1. **Latin America is a small share of the evidence FAO cites.** Of the DOI-referenced evidence in the 23 reports with extractable references, 10.8 % has at least one author from the six countries. The United States appears in 44.1 % and the United Kingdom in 19.1 %. Brazil leads the region (4.3 %), followed by Mexico (3.1 %) and Colombia (2.1 %). Most cited evidence is journal articles (72 %) and reviews (14 %). The median lag between publication and citation in a flagship report is four years.

2. **Colombia punches above its size.** Colombia produces fewer articles than Brazil or Mexico (896 against 1,948 and 1,151) but has the highest share cited in reports or by policy organisations (23.9 %, against 7.9 % for Brazil). Its normalised impact is also among the highest (median FWCI 1.99). Two-thirds of its output (64.6 %) involves partners outside Latin America, largely through CGIAR centres hosted in the country (CIAT, now the Alliance of Bioversity International and CIAT). Its policy visibility therefore depends heavily on international partnerships.

3. **Citation is not contribution.** 23 corpus articles are cited in at least one flagship report. Each was assessed with a Bayesian process-tracing rubric. The rubric has six observable tests: temporal precedence, citation, use in several reports, co-authorship with FAO or technical partners, top-10 % impact, and citation by other policy organisations. Eight cases reach "very strong" confidence of contribution, robust in more than 98 % of 200 sensitivity scenarios that vary priors and error rates. Eight remain "weak": they are cited as context, but no other trace supports an influence claim. Examples of strong cases are a study of fisheries management and stock status (cited in SOFIA 2022 and 2024) and the TAPE tool for agroecology performance, co-authored with FAO (cited in SOFI 2023 and SOLAW 2025).

4. **The discourse frames science as a constant, while the policy themes rotate.** In 13,700 text segments from the reports, the science, innovation and evidence frame appears in 29–39 % of segments every year. Nutrition (16–43 %) and climate resilience (14–48 %) rise and fall with each edition's theme. Between 2020–21 and 2024–25 the clearest movers from science into policy language are "true cost accounting" (+5.6 percentage points of segments) and "agrifood systems" (+4.6). "Cost of a healthy diet", introduced in SOFI 2020, declined after its launch edition (−1.6). Uptake can be episodic and tied to a single report, not cumulative (chapter 6).

## Limitations

- **Coverage bias**: literature without a DOI (grey literature, national reports, theses) is invisible to both this method and commercial tools such as Overton. Latin American evidence is especially affected.
- **Query bias**: an English-language query favours internationally co-authored work, which may inflate the regional share of top-cited papers. Comparisons between countries are valid; comparisons with world baselines are not.
- **Attribution**: the probabilities in the rubric are analyst judgements, made explicit and stress-tested. Interviews with report authors would be needed to move any case from "strong" to "established".

## Recommendations for an STI uptake monitoring system

1. Track annually the five baseline indicators in `salidas/marco_monitoreo.csv` (output, normalised impact, policy-citation rate, FAO flagship citations, cases with strong contribution).
2. Extend the open Overton replica to national policy documents (FAOLEX, ministry repositories), where Spanish- and Portuguese-language evidence is more likely to appear.
3. Pair each annual quantitative update with 5–10 contribution-tracing interviews on the strongest cases. Use the evidence rubric of chapter 7 to keep judgements comparable across years.

*Methods, code and data: chapters 1–8 of this book; interactive dashboard: [tablero](https://mromerot.github.io/cienciometria/tablero/).*
