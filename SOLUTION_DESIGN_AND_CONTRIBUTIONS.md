# Aswenna: Solution Design, User Requirements and Research Contributions

**Project:** Aswenna (අස්වැන්න) — Agricultural Decision Support System  
**Document date:** 29 October 2026  
**Scope:** Main project components and the integrated partner research components  
**Audience:** Farmers, agricultural officers, supervisors, examiners and developers

## How to read this document

This document explains what each section of the application does, why it exists, which user needs it addresses, and the reasoning behind its design. It is suitable as a detailed reference when preparing a proposal, progress presentation, research report or demonstration.

Each component includes the three requested subsections:

1. **How the Solution will address the Sub-Problem**
2. **User Requirements addressed by the solution**
3. **Design Excellence/Contribution**

Additional sections explain the overall design, distinctive contributions, example workflows, evaluation evidence and remaining research work.

The descriptions reflect the implementation and local research artifacts reviewed for this document. They distinguish an **implemented feature**, a **historically evaluated model**, an **illustrative calculation**, and a **capability still requiring field validation**. These are different levels of evidence.

The main project and the partner's imported work are identified separately for contribution reporting. This document does not assign student names or percentages of ownership; those should be agreed by the research team.

## Contents

- [1. Project overview and the main problem](#1-project-overview-and-the-main-problem)
- [2. Stakeholders and user requirements](#2-stakeholders-and-user-requirements)
- [3. How the integrated solution works](#3-how-the-integrated-solution-works)
- [4. Cultivation cost prediction](#4-cultivation-cost-prediction)
- [5. Market price prediction](#5-market-price-prediction)
- [6. Farm Journey](#6-farm-journey)
- [7. Profit Calculator](#7-profit-calculator)
- [8. Logistics and economic centres](#8-logistics-and-economic-centres)
- [9. Agricultural advisory agent](#9-agricultural-advisory-agent)
- [10. Cost optimization and separate-plot resource planning](#10-cost-optimization-and-separate-plot-resource-planning)
- [11. Language, voice and accessible interaction](#11-language-voice-and-accessible-interaction)
- [12. Cultivation Reports](#12-cultivation-reports)
- [13. Partner research components](#13-partner-research-components)
- [14. Design Excellence of the Overall Solution](#14-design-excellence-of-the-overall-solution)
- [15. What is Unique in Your Solution](#15-what-is-unique-in-your-solution)
- [16. Example end-to-end user journeys](#16-example-end-to-end-user-journeys)
- [17. Evaluation evidence and interpretation](#17-evaluation-evidence-and-interpretation)
- [18. Research boundaries and next validation steps](#18-research-boundaries-and-next-validation-steps)
- [19. Report-ready contribution statements](#19-report-ready-contribution-statements)
- [20. Glossary](#20-glossary)
- [21. Evidence and implementation references](#21-evidence-and-implementation-references)

## 1. Project overview and the main problem

Agricultural decisions are connected. A farmer cannot make a useful planting decision from a predicted crop price alone. The farmer also needs to consider cultivation expenses, available cash, land area, planting time, input quantities, labour availability, crop health and the cost of reaching a buyer.

Relevant information is often spread across cultivation surveys, market bulletins, crop calendars, printed guidance and separate software tools. Turning these sources into a practical decision requires time, numerical skills and knowledge of the limitations of each source.

Aswenna addresses this fragmentation through one application. It combines financial planning, market information, calendar guidance, conversational access and the partner's input-planning and crop-health features within a shared interface.

The intended outcome is **better-informed planning and comparison**, rather than an automatic guarantee of higher profit or a replacement for agricultural officers.

### 1.1 Main sub-problems

| ID | Sub-problem | Why it matters | Main responding components |
|---|---|---|---|
| SP-01 | Farmers have difficulty estimating cultivation expenses before planting. | Insufficient funds can interrupt cultivation; excessive estimates can discourage feasible plans. | Cultivation Cost Estimator; cost explanation and benchmarking |
| SP-02 | Future selling prices are uncertain and historical market records are difficult to interpret. | A crop can appear attractive at planting time but face a different price at harvest. | Market Price Prediction; dated price evidence in the agent |
| SP-03 | Crop activities and timing are difficult to organize from printed calendars. | Planning requires understanding the sequence of preparation, planting, feeding, protection and harvest. | Farm Journey |
| SP-04 | Selling price alone does not reveal the farmer's financial outcome. | Yield, production costs, losses and transport can change the result. | Profit Calculator; logistics and channel comparison |
| SP-05 | Farmers need to examine alternatives under limited land and budgets. | The original crop plan may not make the best use of the available planning budget. | Optimization and separate-plot resource planner |
| SP-06 | Technical screens and long explanations can be difficult to use quickly. | Farmers and officers need clear answers without repeatedly entering the same details. | Advisory agent; answer-first presentation; language and voice support |
| SP-07 | Farmers need a practical estimate of physical inputs and labour needs. | A rupee total alone does not explain how much seed, fertilizer or work is represented. | Partner Input & Labour Planner; Input Budget Check |
| SP-08 | Farmers need help recognizing possible leaf problems. | Delayed investigation can allow problems to spread, while an incorrect confident result can cause harm. | Partner Leaf Disease Check |
| SP-09 | Officers and researchers need consistent cultivation reporting and evidence review. | Manual editing and repeated calculations can introduce inconsistencies. | Cultivation Reports; model insights; source and discrepancy views |

### 1.2 Four important distinctions

| Term | Meaning in this project |
|---|---|
| Full economic cultivation cost | Includes the value of imputed resources, such as family labour, within the survey accounting framework. |
| Approximate cash cost | Estimates the money that must be paid out, excluding some imputed resources. It is not identical to economic cost. |
| Input and labour expenditure | The partner component's narrower seed, fertilizer and labour total. It does not include every production expense. |
| Profit scenario | A calculation using specified costs, yield, selling price and other assumptions. It is not automatically a validated forecast of future farm profit. |

These distinctions prevent apparently different totals from being treated as contradictions when they actually measure different things.

## 2. Stakeholders and user requirements

### 2.1 Main stakeholders

**Farmers** need understandable estimates, quick comparisons, clear units and information relevant to their own crop and location. They also need to know when the system cannot confidently answer.

**Agricultural officers** need traceable sources, visible assumptions, the ability to inspect details, and a way to discuss a farmer's situation without relying on unexplained model outputs.

**Researchers and supervisors** need reproducible calculations, appropriate model evaluation, clear attribution of contributions, and a separation between demonstrated implementation and claims awaiting further evidence.

**Developers and maintainers** need a modular system in which one model can be updated without unexpectedly changing another component.

### 2.2 Requirements addressed

The following are requirements expressed or implied by the project goals and implemented workflows. They are a traceability framework for this document, not a claim that every requirement has already passed a formal stakeholder acceptance study.

| ID | User requirement | Components addressing it |
|---|---|---|
| UR-01 | Estimate cultivation expenses for a specified crop, district, season, irrigation category and land area. | Cost Estimator; advisory agent |
| UR-02 | Distinguish economic cost, cash needs and narrower input expenditure. | Cost Estimator; Profit Calculator; partner planner and budget check |
| UR-03 | Explain an estimate and display its uncertainty and assumptions. | Cost breakdowns; model explanations; price ranges; model insights |
| UR-04 | Explore stored historical prices and forecasts over supported horizons. | Market Price Prediction; agent |
| UR-05 | Organize cultivation activities around a crop calendar and planting date. | Farm Journey |
| UR-06 | Understand income, production cost and the effect of selling arrangements. | Profit Calculator |
| UR-07 | Consider transport distance, vehicle capacity, trips, fuel and handling losses. | Logistics; selling-channel comparison |
| UR-08 | Compare land and budget allocations across supported crops. | Separate-plot resource planner |
| UR-09 | Ask related questions conversationally and correct earlier farm details. | Advisory agent |
| UR-10 | Ask for seed quantities, historical fertilizer spending or a purchase budget with clear units. | Knowledge tools; purchase arithmetic; partner input planner |
| UR-11 | Use Sinhala, Tamil or English interface text where provided. | Shared language switch and translation catalogs |
| UR-12 | Use Sinhala or English voice input, review the transcript and optionally hear an answer. | Local speech recognition; assistant read-aloud |
| UR-13 | Obtain an indicative leaf-image assessment for supported crops. | Leaf Disease Check |
| UR-14 | Save and compare planning scenarios within the browser. | Main plan storage; partner scenario comparison |
| UR-15 | Inspect source evidence, model limitations and evaluation information. | Agent citations; model registry; partner insights; report review |
| UR-16 | Prepare and review cultivation report drafts consistently. | Cultivation Reports |
| UR-17 | Use one main application instead of navigating separate student systems. | Unified frontend, navbar and API integration |
| UR-18 | Receive clear missing-data and unsupported-combination responses. | API validation; agent clarification; source-aware displays |

## 3. How the integrated solution works

The application has three broad layers:

1. **Interaction layer:** The farmer or officer uses forms, maps, charts, the guided journey, conversation or voice.
2. **Decision and calculation layer:** The system validates inputs, invokes an appropriate model or deterministic tool, and calculates the relevant result.
3. **Evidence layer:** Models and tools rely on registered survey data, market records, structured calendars and the partner's model artifacts.

The language model is one way to access this system. It is not the calculator behind every number.

### 3.1 Architecture

~~~mermaid
flowchart TD
    U["Farmer / Agricultural officer"] --> UI["Main Aswenna interface"]
    UI --> COST["Cultivation Cost Estimator"]
    UI --> PRICE["Market Price Prediction"]
    UI --> JOURNEY["Farm Journey"]
    UI --> PROFIT["Profit and logistics scenarios"]
    UI --> CHAT["Advisory agent"]
    UI --> REPORT["Cultivation Reports"]
    UI --> PARTNER["Integrated input and leaf-check pages"]

    COST --> SHARED["Shared cost calculation"]
    CHAT --> TOOLS["Guarded tools and source retrieval"]
    TOOLS --> SHARED
    TOOLS --> PRICE
    TOOLS --> PLAN["Bounded land / budget planner"]
    TOOLS --> KB["Registered calendar and survey evidence"]
    PLAN --> SHARED
    PROFIT --> SHARED
    PROFIT --> PRICE
    JOURNEY --> KB

    PARTNER --> BRIDGE["Main API: /api/research"]
    BRIDGE --> WORKER["Private local research worker"]
    WORKER --> INPUT["Input / labour models and pricing"]
    WORKER --> LEAF["Crop-specific ONNX image models"]
~~~

The diagram shows functional connections, not a claim that every raw file is automatically indexed. Cultivation Reports also performs its report calculations locally in the browser. The partner's leaf models are available through their screens and API; they have not silently become disease-diagnosis tools in the conversational agent.

### 3.2 Why integration matters

One interface reduces navigation effort, but integration also requires the components to agree about meanings. A cost total must identify its accounting scope. A price must identify whether it is retail or a farmer's selling quote. A calendar quantity must not be confused with a predicted purchase quantity.

The project's integration contribution therefore includes **shared calculations where appropriate and explicit separation where the evidence or accounting basis differs**.

## 4. Cultivation cost prediction

### 4.1 How the Solution will address the Sub-Problem

This section addresses SP-01: estimating cultivation expenditure before the farmer commits resources.

The Cost Estimator accepts the farm context and returns an estimate based on the deployed cultivation cost model. The surveyed crop catalog covers 23 crops, but the system does not assume that every crop is supported in every district, season and irrigation combination.

**Main model inputs**

| Input | Why it is relevant |
|---|---|
| Crop | Cultivation systems and resource requirements differ between crops. |
| District | Historical costs differ by recorded location. |
| Season | Maha and Yala records represent different cultivation contexts. |
| Irrigation category | Irrigated, rainfed and recorded Unspecified categories are distinguished. |
| Reference year | Provides temporal context for the estimate. |
| USD/LKR exchange-rate input | Represents macroeconomic cost conditions within the model design. |
| Previous-season cultivation cost | Provides historical expenditure context where available under the engine's lookup policy. |

Land area and an optional expected-yield scenario are then handled by the integrated calculation layer.

**Main outputs**

- Predicted cultivation economic cost, with per-acre and farm-total meanings clearly separated.
- An approximate cash-cost view derived from historical cash/economic accounting ratios.
- A nominal 80% base-model cost interval.
- Separately identified scenario totals and transformed bounds when area or yield adjustments apply.
- Historical labour, material and machinery allocations for explaining the cost composition.
- Model-driver explanations where the explanation path is available.

The deployed model is an **ExtraTrees regressor** in a transformed-target pipeline, identified as extratrees_champion_v2. Older GradientBoosting results in archived documentation describe an earlier research stage.

### 4.2 User Requirements addressed by the solution

This component primarily addresses UR-01, UR-02, UR-03 and UR-18.

A farmer can answer: “What approximate cultivation expenditure should I plan for this crop and this farm context?” An officer can inspect the accounting basis and discuss why a result might differ from the farmer's cash budget.

If a requested combination is not observed in the supported survey data, the system returns an unsupported-combination response with observed alternatives. It does not silently change the district to obtain a number. Importantly, missing survey coverage does not prove that cultivation is agriculturally impossible.

### 4.3 Design Excellence/Contribution

**Planning-time modeling.** The model uses information intended to be available for planning. It does not require the farmer's eventual realized profit as an input to predict cost.

**Sri Lankan economic context.** Reference year, exchange-rate context and regime-sensitive uncertainty help represent a cost environment that changes across years.

**Shared engine consistency.** The Cost Estimator and the agent's direct cost tool use the shared cost calculation. This resolves the earlier risk that the same question could produce different amounts in different screens because of different defaults or area-scaling rules.

**Explainable presentation.** A user can move from the main estimate to its drivers and accounting breakdown. Historical component shares are identified as allocations, rather than falsely presented as separately predicted labour, machinery and material models.

**Unit discipline.** A per-acre amount is not compared directly with a whole-farm amount. This matters especially for multi-acre budgeting and expenditure benchmarking.

### 4.4 What the result does and does not mean

The cash-cost view uses historical relationships and is approximate. Model explanations show association within the fitted model; they do not prove that changing one input will causally reduce expenditure.

The area/yield sensitivity uses configured scenario parameters: harvest share 0.30, harvest elasticity 0.85 and acreage elasticity -0.06. These permit a planning comparison, but they are not independently validated causal savings.

The base-model interval is a regime-stratified multiplicative log-residual interval. It must not be confused with the optimizer's separate empirical conformal benchmark interval. The scenario bounds do not establish a new independently calibrated uncertainty model.

**Evidence:** [Model status](MODEL_STATUS.md), [shared-engine alignment](ENGINE_ALIGNMENT_REPORT.md), [cost implementation](profit_engine/cost_engine.py), [profit and cost accounting](profit_engine/README.md).

## 5. Market price prediction

### 5.1 How the Solution will address the Sub-Problem

This section addresses SP-02: understanding market-price patterns and uncertainty over the planning horizon.

The price component organizes historical vegetable-price records into time series, produces forecasts at supported horizons, and presents history and uncertainty ranges visually. The deployed catalog contains 32 retail commodity series.

The source reporting calendar has **48 reporting periods per year**, because each month contains four reporting weeks. This is important for seasonal lags and must not be treated as a conventional 52-week calendar.

The deployed selected model differs by horizon:

| Supported horizon | Selected deployed model | Plain-language interpretation |
|---|---|---|
| 1 reporting step | Lasso | A regularized regression model for the shortest supported horizon. |
| 4 reporting steps | AutoARIMA | A statistical time-series model for the four-step horizon. |
| 8 reporting steps | CatBoost | A tree-based boosting model for the eight-step horizon. |
| 12 reporting steps | Transformer | A sequence model for the longest deployed horizon. |

The interface presents stored historical prices, a forecast point, available 80% interval bounds, and the relevant origin and target dates.

### 5.2 User Requirements addressed by the solution

This component addresses UR-03, UR-04, UR-06 and UR-15.

Farmers can inspect how the selected commodity's recorded price has changed and compare supported forecast horizons. Officers can explain that the central estimate is only one possible outcome and use the range to discuss uncertainty.

The agent can also retrieve dated price evidence without requiring the farmer to manually find the price screen.

### 5.3 Design Excellence/Contribution

**Chronological evaluation design.** The research pipeline uses chronological partitions, expanding-window evaluation and horizon-aware gaps to reduce the risk of training with information that would not have existed at the forecasting date.

**Causal feature construction.** Lagged values, rolling statistics and category signals are designed around historical availability. The documented cleaning policy avoids using future values to fill earlier gaps.

**Horizon-specific selection.** The deployment does not assume one algorithm must be best for every forecasting distance.

**Artifact traceability.** Frozen model files and a manifest identify the deployed models. Runtime caching supports repeatable and faster access to stored forecasts.

**Honest missing data.** Missing historical values are excluded and counted as gaps instead of being displayed as zero prices. Missing calibrated intervals are not replaced with an invented percentage range.

### 5.4 Essential interpretation

These are **retail prices**, not automatically farm-gate offers or wholesale quotations at an economic centre.

The reviewed deployed origin is **25 August 2026**. On the date of this document, some stored target dates have already elapsed. Those outputs are archived forecasts, not live quotations for today.

The runtime currently approximates target dates by adding seven calendar days per horizon step. This is not an exact mapping of the source's four-reporting-period monthly calendar. The deployed 95% interval is unavailable; older general pipeline descriptions should not be used to claim it is currently served.

**Evidence:** [Price pipeline documentation](Price%20folder/veg_price_forecasting/README.md), [deployed artifact and uncertainty status](MODEL_STATUS.md), [engine parity audit](ENGINE_ALIGNMENT_REPORT.md).

## 6. Farm Journey

### 6.1 How the Solution will address the Sub-Problem

This section addresses SP-03: translating crop-calendar information into a practical sequence of farm activities.

Farm Journey guides the user through cultivation from crop selection to a final summary. The user supplies details such as crop, location or zone, season, planting date and acreage. Where supported by the selected calendar, the system organizes varieties, planting windows, operations, fertilizer timing, crop-health guidance and harvest information.

### 6.2 Main stages

| Stage | Purpose | Information or action |
|---|---|---|
| 1. Choose | Establish the crop. | Select and search available crop entries. |
| 2. Locate | Establish the cultivation context. | Review district, zone and relevant cultivation scenario. |
| 3. Plan the season | Connect the calendar to a planned start. | Select season and planting date; inspect available planting windows. |
| 4. Prepare land | Organize preparation. | View relevant land-preparation operations from the calendar. |
| 5. Plant | Understand planting information. | Review available seed, variety and spacing references; specify acreage. |
| 6. Feed | Organize fertilizer information. | View recorded application stages, quantities and timing where available. |
| 7. Water and weather | Understand seasonal context. | Review recorded irrigation/weather-related calendar information. |
| 8. Protect | Review crop-protection context. | Explore retained pest, disease and integrated-management references. |
| 9. Harvest | Understand expected timing references. | Review recorded crop duration or approximate calendar harvest windows. |
| 10. Sell and profit | Move toward financial planning. | Explore the associated selling/profit workflow. |
| 11. Summary | Review the plan. | Inspect the assembled cultivation plan and source-related details. |

The journey planner can calculate dates from an available day/week offset and the selected planting date. When the source provides only a general seasonal window, the output is approximate. If relevant information is unavailable, the interface should be interpreted as having a gap rather than as evidence that no activity is needed.

### 6.3 User Requirements addressed by the solution

This component addresses UR-05, UR-10, UR-11, UR-14 and UR-15.

It supports farmers who find a sequence of activities easier to understand than a large technical document. Officers can use the same view to explain the cultivation cycle and identify information requiring local confirmation.

Local plan saving allows a user to return to recorded inputs and progress in the same browser.

### 6.4 Design Excellence/Contribution

**Process-oriented guidance.** The interface follows the farmer's sequence of work instead of presenting unrelated data panels.

**Transformation of source material into structured plans.** Calendar records become dated operations, stage-based displays and acreage-scaled quantity references where the source supports them.

**Visible agronomic context.** The system distinguishes varieties, cultivation scenarios and seasonal conditions, rather than treating a crop name as sufficient for every instruction.

**Visual explanation.** Interactive 3D scenes, field layouts and timelines help communicate stages and quantities. They are educational illustrations, not measured replicas of the farmer's field.

**Source preservation.** Historical source files, years and available references are retained for review.

### 6.5 Boundaries

Many source calendars are historical transcriptions, generally dated 2013, and still need crop-expert review. Calendar weather symbols are seasonal context, not a live weather forecast. A calendar reference yield is not a prediction of the farmer's actual harvest.

The calendar's fertilizer shopping list represents quantities, not current purchase prices. Calendar rates, historical survey input use and the partner's predicted quantities have different meanings and should not be substituted for one another without review.

The timeline animation can contain illustrative milestones; the crop-specific plan and its source details take priority over interpreting an animation as a measured growth forecast.

**Evidence:** [Journey planner](profit_engine/frontend/src/services/journeyPlanner.js), [journey feature](profit_engine/frontend/src/features/journey), [knowledge and source boundaries](FARMER_KNOWLEDGE.md), [advice evidence audit](ADVICE_EVIDENCE_AUDIT.md).

## 7. Profit Calculator

### 7.1 How the Solution will address the Sub-Problem

This section addresses SP-04: understanding the financial implications of a farm plan.

The calculator combines production-cost estimates with user-selected yield and selling assumptions. It helps the farmer inspect how income and expenses change under different scenarios.

The main relationships are:

~~~text
Total harvest = expected yield per acre × cultivated acres

Saleable quantity = total harvest × (1 − assumed handling-loss fraction)

Sales revenue = saleable quantity × scenario selling price

Illustrative net return = sales revenue − cultivation cost − relevant logistics costs
~~~

The system distinguishes selling to a collector at the farm gate from transporting produce to an economic centre. It can also include a separate illustrative leafy-crop cash-flow scenario under configured assumptions.

### 7.2 User Requirements addressed by the solution

This component addresses UR-02, UR-03, UR-06 and UR-07.

A farmer can ask:

- How does my expected harvest affect the revenue calculation?
- What happens if the offered selling price is lower?
- Does a higher destination price still compensate for transport and losses?
- How does economic profit differ from the immediate cash requirement?

### 7.3 Design Excellence/Contribution

**Financial integration.** The calculator connects cultivation expense, harvest quantity and marketing expenditure instead of presenting price and cost independently.

**Shared cultivation accounting.** It uses the common cost calculation, improving agreement with the Cost Estimator for equivalent inputs.

**Price-basis transparency.** A user-entered market quote can be used for the destination scenario. If no quote is available, the retail forecast is explicitly identified as an illustrative selling-price proxy.

**Separation of production and selling expenses.** The farmer can see why sending a crop to market adds expenses beyond on-farm cultivation.

**Interactive sensitivity.** Changing a price, expected yield or transport assumption lets the user investigate a decision rather than accept one unexplained recommendation.

### 7.4 Worked example: explanation only

The following values are hypothetical and are not a live model response.

| Item | Sell at farm gate | Transport to market |
|---|---:|---:|
| Harvest before losses | 5,000 kg | 5,000 kg |
| Assumed saleable quantity | 5,000 kg | 4,750 kg after 5% loss |
| Assumed selling price | LKR 100/kg | LKR 120/kg |
| Revenue | LKR 500,000 | LKR 570,000 |
| Cultivation cost | LKR 400,000 | LKR 400,000 |
| Additional logistics cost | LKR 0 | LKR 40,000 |
| Illustrative net return | LKR 100,000 | LKR 130,000 |

Under these assumptions, transporting produce gives LKR 30,000 more. A different loss rate, quote, load or transport cost could reverse the result. This is the decision the calculator helps the user inspect.

### 7.5 Boundaries

The application does not return a validated preferred selling channel. A retail forecast does not establish the price a buyer will pay the farmer.

Yield, handling losses, transport allowances and leafy-crop yields/costs contain scenario assumptions. The leafy-crop option does not validate agronomic compatibility or demonstrate a scientifically optimized intercropping system.

**Evidence:** [Profit formulas and accounting](profit_engine/README.md), [unified API](profit_engine/api.py), [model status](MODEL_STATUS.md).

## 8. Logistics and economic centres

### 8.1 How the Solution will address the Sub-Problem

A market with a higher price may still produce a lower net return if transport is expensive. This component addresses the logistics part of SP-04.

The system represents 14 economic centres and vehicle information, including payload and fuel-related assumptions. Within the selling scenario, it calculates required trips, round-trip distance and corresponding transport deductions.

~~~text
Trips = ceiling(harvest load ÷ vehicle payload), subject to the scenario's minimum-trip rule
Round-trip distance = trips × 2 × one-way distance
Fuel cost = distance ÷ fuel efficiency × fuel price
~~~

Additional configured wear and per-trip charges are included in the implementation's logistics scenario.

### 8.2 User Requirements addressed by the solution

This component addresses UR-06 and UR-07. It helps farmers understand the consequences of vehicle choice, distance and load size, and gives officers a consistent way to discuss the trade-off between a nearby buyer and a more distant market.

### 8.3 Design Excellence/Contribution

The design turns location information into a financial decision input. Payload constraints are important: a cheap vehicle may require several trips for a large harvest. Distance is therefore evaluated together with quantity, rather than as a map-only feature.

The map and centre metadata also make the available selling network easier to explore.

### 8.4 Boundaries

Stored distances, configured charges and entered fuel prices are planning inputs. The system does not establish current road conditions, live freight quotations, buyer acceptance or real-time market capacity. Optional location-related interface features should not be described as continuous farm tracking.

**Evidence:** [Profit and logistics equations](profit_engine/README.md), [economic-centre data](profit_engine/economic_centres.csv), [vehicle data](profit_engine/vehicles.csv).

## 9. Agricultural advisory agent

### 9.1 How the Solution will address the Sub-Problem

This section addresses SP-06: making the underlying tools and registered knowledge easier to access through ordinary questions.

The agent supports questions such as:

| Example question | Appropriate response path |
|---|---|
| “What is the cost of one acre of irrigated potato in Badulla for Maha?” | Invoke the shared cultivation cost engine. |
| “I am from Kandy. What crops can I explore?” | Retrieve district survey/calendar evidence and ask for relevant field details. |
| “How much seed do I need for two acres of hybrid maize in the dry zone?” | Retrieve the matching source rate/range and scale it explicitly. |
| “Urea 100 kg at LKR 150/kg and TSP 50 kg at LKR 200/kg: what will it cost?” | Perform deterministic purchase-budget arithmetic. |
| “When should I plant this crop for Maha?” | Retrieve a matching historical calendar window where available. |
| “What is the stored tomato price or supported forecast?” | Query the price service and retain its date and retail basis. |
| “How can I optimize the cost of this plan?” | Invoke the bounded land/budget planning workflow after confirming the needed context. |

### 9.2 User Requirements addressed by the solution

This component addresses UR-01, UR-04, UR-08, UR-09, UR-10, UR-12, UR-15 and UR-18.

It reduces repeated form entry and makes calculations available to users who may not know which technical screen or model they need. It can also ask for missing information instead of requiring the farmer to understand the full input schema in advance.

### 9.3 Design Excellence/Contribution

**Tool-based numerical reasoning.** The language model does not invent the cultivation total, fertilizer bill or land allocation. Supported requests invoke registered tools; the response is checked against their facts.

**Hybrid operation.** The system combines local language-model support with deterministic recognition and response templates. Supported template routes can operate without language-model generation; this is not unrestricted offline question answering.

**Bounded farm context.** Explicit details from the last six user questions can support recognized follow-ups. Corrections replace earlier values, and a new-farm action clears the in-memory conversation. Assistant-generated text is not treated as new farm evidence.

**Clarification before unsupported assumptions.** Missing district, season, irrigation or area can trigger a follow-up. The previously reported “potato in badualla” example now recognizes Badulla and asks for the missing season rather than requiring an irrelevant zone for the cost tool.

**Source-linked answers.** Knowledge responses retain registered source references. Source access is bounded to registered evidence, rather than opening arbitrary file paths supplied in a question.

**Answer-first interaction.** The concise result is followed by essential qualifications. Longer explanation and source/calculation details are available separately, saving time for farmers and officers.

### 9.4 Knowledge coverage

The knowledge tools use registered, structured calendar and survey information with topic selection and lexical retrieval. This is not a claim that the entire raw folder has been indexed into a general neural retrieval system.

A district crop list shows evidence to investigate, not proof of the best crop for a particular field. Seed references retain relevant ranges and method distinctions. A fertilizer purchase total uses quantities and prices supplied for the products; it does not become a fertilizer-dose recommendation.

For example, the explicit purchase question above gives:

~~~text
100 × 150 + 50 × 200 = LKR 25,000
~~~

That amount covers those two products only. It does not automatically include transport or application labour, and the total kilograms are not multiplied by acreage again.

### 9.5 The interactive adviser

The animated adviser, greeting, listening/thinking/speaking states and optional read-aloud make the interaction more approachable. They communicate application state and help users notice when a question is being processed.

The avatar is a presentation mechanism. It does not itself provide additional expertise, awareness of the field or independent agronomic validation.

### 9.6 Boundaries

The agent cannot reliably answer every agricultural question, certify suitability, diagnose every disease or prescribe unvalidated chemical interventions. Unsupported knowledge requests may return no evidence or require clarification.

The partner's disease classifiers are integrated features but are not automatically callable diagnostic tools in the current cost agent.

**Evidence:** [Farmer knowledge design](FARMER_KNOWLEDGE.md), [agent completion and release criteria](AGENT_COMPLETION.md), [conversation evaluation](REPORT_HANDOFF.md), [engine alignment](ENGINE_ALIGNMENT_REPORT.md).

## 10. Cost optimization and separate-plot resource planning

### 10.1 How the Solution will address the Sub-Problem

This section addresses SP-05: exploring alternatives after an initial cost estimate.

The project supports several related but different activities:

| Activity | Question addressed | Meaning of the output |
|---|---|---|
| Expenditure benchmarking | “Is my reported spending high or low relative to the model's survey-based reference?” | A comparison using the appropriate accounting basis and interval. |
| Historical crop/scenario comparison | “What do the registered historical records show about alternatives?” | Historical references, not validated future-profit rankings. |
| Separate-plot land/budget planning | “How could I divide this land among supported crops within this budget?” | Feasible allocations within a declared bounded search. |

The separate-plot planner can use the original crop plan's recalculated cash estimate as a whole-farm budget ceiling, or a budget explicitly supplied by the user. An explicitly economic-cost budget is handled separately from a cash budget.

### 10.2 How the allocation works

1. Confirm district, season, recorded irrigation category and total acreage.
2. Identify eligible crops with the required matching evidence.
3. Obtain crop costs through the shared cost calculation.
4. Divide the available land into 5% allocation units.
5. Enumerate supported allocations containing up to three distinct crops.
6. Reject allocations that exceed the selected point-cost budget or land area.
7. Score feasible plans using the declared historical margin-reference objective.
8. Show the supported single-, two- and three-crop options, including any unused land.

Naming specific crops restricts the candidate set. A request to use all the land excludes partial-land plans. Otherwise, leaving some land unplanted is permitted and displayed.

The objective can be summarized as:

~~~text
Historical plan reference =
sum(each crop's historical margin reference per acre × its allocated acreage)
~~~

The current comparable examples require common annual records with Year_Start 2023 and 2024. Each crop's yearly margin is computed within matched survey rows, reduced to an annual median when needed, and combined across the same two years.

### 10.3 User Requirements addressed by the solution

This component addresses UR-02, UR-03, UR-08 and UR-18.

It supports the farmer who has already obtained an estimate and now wants to examine alternative uses of the same planning resources. It also makes cash versus economic budgeting explicit.

### 10.4 Design Excellence/Contribution

**An actionable follow-up to prediction.** The system moves beyond reporting one cost and supports a constrained comparison that a farmer can discuss with an officer.

**Reproducible search.** Allocation arithmetic is deterministic. The language model does not choose arbitrary acreages or manufacture a financial result.

**Cost consistency across tools.** Alternative plot sizes reuse the estimator's calculation and the original unrounded model point, reducing rounding drift and disagreement between the agent and calculator.

**Comparable historical windows.** Requiring a common reference period avoids comparing one crop's margin from a low-price year with another crop's margin from an unrelated high-price year.

**Visible constraints.** The user can see the budget basis, allocated land, number of crops and unused acreage. Diversification is not forced to appear better than a single crop.

### 10.5 What “optimization” means here

The planner finds an optimum only within its candidate set, 5% grid, objective and constraints. It is not proof of maximum future farm profit.

The two annual records are aggregates, not two independent farms. A mixture of historical crop margins is not an observed mixed-farm outcome.

The search does not currently constrain physical water volumes, the weekly labour calendar, machinery capacity, soil suitability, crop compatibility, rotation or buyer demand. The partner's labour estimates have not yet been converted into physical labour constraints in this allocation optimizer.

This feature splits land into **separate crop plots**. It does not model two crops growing in the same rows, agronomic intercropping benefits or shared-input discounts. Budget feasibility uses point estimates and is not a guarantee that actual spending will remain below the ceiling.

**Evidence:** [Resource-planning specification](RESOURCE_PLANNING.md), [allocation engine](agent/resource_planner.py), [optimizer status](MODEL_STATUS.md).

## 11. Language, voice and accessible interaction

### 11.1 How the Solution will address the Sub-Problem

Language and interface complexity are part of SP-06. A technically correct result has limited value if a farmer cannot understand it or enter a question comfortably.

The frontend provides a shared **English / Sinhala / Tamil** switch. It updates navigation, labels and supported display text while retaining the canonical input codes and numerical values used by the models.

The assistant additionally supports editable Sinhala/English speech transcription and optional synthetic read-aloud.

### 11.2 User Requirements addressed by the solution

This component addresses UR-09, UR-11, UR-12 and UR-17.

It helps users who prefer local-language interfaces, find typing difficult, or benefit from hearing a short answer. The transcript remains editable so the farmer can correct a crop name, location, acreage or money amount before sending.

### 11.3 Design Excellence/Contribution

**One preference across the application.** The imported pages follow the main language preference rather than introducing a competing language selector or navigation system.

**Display-only translation.** A translated crop name does not replace the canonical crop code in an API request. Calculator values are preserved when the language changes.

**Search in local names.** Crop and district search can match localized labels where available, reducing the need to know English spellings.

**Review before reasoning.** Speech recognition and agricultural reasoning are separate stages. The user reviews the transcript before it becomes a question to the agent.

**Local speech execution.** The installed recognition and speech models can run on the application's server without requiring a paid external speech API for each farmer request. CPU operation remains possible; compatible GPU support can reduce latency.

**Progressive disclosure.** Short answers, expandable explanations and source details allow a quick first reading without removing information needed by an officer.

### 11.4 Current capability matrix

| Capability | English | Sinhala | Tamil |
|---|---|---|---|
| Global frontend language choice | Available | Available as a review-stage translation | Available as a review-stage translation |
| Supported structured assistant presentation | Available | Available through fact-based response templates | Available through structured fact-based summaries for supported outputs |
| General question understanding | Within the bounded supported assistant workflows | Within supported Sinhala recognition and dialogue coverage | Not implemented as general Tamil question understanding |
| Speech transcription | Available with the optional local runtime | Available with the optional local runtime | Not implemented |
| Synthetic read-aloud | Available where the runtime/device voice supports it | Available through matching device voices or offline fallback | Available through the implemented offline/device voice path |
| Native agricultural-language acceptance | Needs representative user evaluation | Needs native review and field evaluation | Needs native review and field evaluation |

Local Whisper-based models are used for transcription, with faster-whisper/CTranslate2 runtime support. Offline eSpeak NG is available as a synthetic voice fallback. Initial browser autoplay can be blocked; deliberate interaction may be needed to begin playback.

### 11.5 Cost, connectivity and licensing

Avoiding a per-request paid translation or speech provider is useful for affordability. However, server hosting, electricity, hardware, maintenance and connectivity still have costs.

The whole application should not be described as a fully offline phone application: the browser still needs access to the relevant application backend and its installed model files.

Larger translation catalogs are research drafts. Their development used local translation models, including NLLB-200 under a CC-BY-NC 4.0 research license. It must not be presented as a permissively licensed production translation dependency; commercial distribution and derived assets require a license review. Neither translation model is called at runtime when a farmer changes the interface language.

**Evidence:** [Frontend languages](FRONTEND_LANGUAGES.md), [voice input and evaluation](VOICE_INPUT.md), [Sinhala responses](SINHALA_RESPONSES.md), [speech timing audit](ENGINE_ALIGNMENT_REPORT.md).

## 12. Cultivation Reports

### 12.1 How the Solution will address the Sub-Problem

This component addresses SP-09: preparing, checking and preserving cultivation report calculations.

The report workspace works from prepared cultivation input data. It supports selecting a crop/location table, editing operation values, recording cash subtotals and yield/price details, comparing recalculations with published references, and producing a draft preview.

The initial prepared sample contains 38 tables and 526 operation rows. Its discrepancy review includes 43 flags across 14 tables. Those are characteristics of the sample, not permanent statistics for every report.

### 12.2 User Requirements addressed by the solution

This component addresses UR-03, UR-14, UR-15 and UR-16.

Officers and researchers can investigate how values were calculated, review disagreements with source references, and keep a portable draft. The workspace does not require calling a prediction model to recalculate the report.

### 12.3 Design Excellence/Contribution

**Deterministic accounting.** The report engine applies explicit calculation rules rather than asking a language model to infer totals from prose.

**Missing versus zero values.** A blank included cost does not silently become a confirmed zero. The user must resolve missing numeric costs before a complete total is accepted.

**Immutable published references.** Differences are compared with retained reference values. A flag is a reason to investigate; it is not an automatic claim that the official source is wrong.

**Portable drafts.** Schema-versioned JSON inputs can be downloaded and reimported. HTML report export supports printing or saving as PDF.

**Separation of source grids and accounting operations.** Editing a quantity in the recorded input grid does not silently rewrite an operation's reported cost average.

### 12.4 Boundaries

The browser does not directly import arbitrary Excel workbooks into this report schema. Prepared inputs are required. Changing a season label does not create new observations or clear the old season's values automatically.

Draft saving is local. There is no implemented multiuser approval workflow or server-based report archive. Whole-island values are prepared aggregates; the browser does not reconstruct survey sampling weights.

**Evidence:** [Cultivation Reports documentation](profit_engine/frontend/src/features/cocReports/README.md), [report-generator prototype](COC%20folder/report_generator/README.md).

## 13. Partner research components

The partner's work adds input-level planning and image-based crop-health assessment. Its feature pages now appear in the main Aswenna navbar and use the main layout, language choice and backend entrypoint.

The original standalone frontend layout and Express proxy are not required for the integrated application.

### 13.1 Input & Labour Planner

#### How the Solution will address the Sub-Problem

This component addresses SP-07. A farmer needs more than a total cultivation estimate: purchasing and labour arrangements require quantities and rates.

The partner's models estimate supported seed, Urea, TSP, MOP, labour-day and wage targets from historical cultivation data. Paddy has its own model scope; other supported crops use the pooled scope, subject to target availability and data coverage.

The interface exposes tree, deep-learning and ensemble choices. The deployed tree-side research design includes target-specific models and, for relevant input targets, an average of a model prediction and a district-season median. The wage path uses historical wage information. Not every target uses one identical algorithm.

The user can adjust quantities using sliders. The resulting expenditure is recalculated from the applied quantities and pricing assumptions.

~~~text
Input expenditure =
seed cost + Urea cost + TSP cost + MOP cost + labour cost

Labour cost = total labour-days × daily wage

Workers needed = ceiling(total labour-days ÷ available working days)
~~~

#### User Requirements addressed by the solution

This component addresses UR-02, UR-03, UR-10, UR-15 and UR-18.

It supports purchasing discussions and workforce planning. The distinction between model defaults and user overrides allows a farmer or officer to compare a suggested starting plan with local knowledge.

#### Design Excellence/Contribution

- It connects physical quantities to the budget, making a financial output easier to interpret.
- It labels defaults and overrides, rather than hiding which figures came from a model and which were entered by the user.
- It shows data coverage, ranges and extrapolation notices.
- It distinguishes labour-days from worker count. For example, 10.3 labour-days over 14 working days corresponds to a minimum modeled crew of one worker, not 10.3 people.
- Tree, DL and ensemble interfaces support research comparison without assuming that a more complex model is necessarily superior.

The published forward-chaining input results are mixed. For example, the Urea target shows improvement over its median baseline, while the reported deployed TSP average has worse point MAE than its median baseline. This is why target-specific evidence and baseline comparisons matter.

**Boundary:** These predicted or historically observed quantities are planning estimates, not crop-specific fertilizer prescriptions. Prices are survey/pricing assumptions rather than a new live seed/fertilizer price forecasting service.

### 13.2 Input Budget Check

#### How the Solution will address the Sub-Problem

This feature connects SP-07 with SP-01: determining whether available funds cover the modeled input plan.

It compares a user-entered budget with the point estimate and the available expenditure range. It also provides an approximate cash view and handles planting-material coverage differences for non-paddy crops.

#### User Requirements addressed by the solution

It addresses UR-02, UR-03 and UR-10. A farmer can inspect a shortfall or cushion without having to manually combine quantities and unit prices.

#### Design Excellence/Contribution

The budget check separates the central estimate from the upper estimate. A budget that exceeds the central value may still be exposed to uncertainty.

The cash view recognizes that unpaid family labour and hired labour affect immediate payment requirements differently. Crop-specific planting-material boundaries reduce the risk of applying paddy seed assumptions to every crop.

**Boundary:** This is not a full farm-finance guarantee. Machinery, fuel, irrigation and other excluded expenses can still require money. The imported total range should not be described as a universally calibrated 90% probability that a farmer will remain within budget.

### 13.3 Input Plan Comparisons

#### How the Solution will address the Sub-Problem

This feature lets the user save up to four input scenarios, compare expenditure, inspect differences and reload a chosen plan.

It complements the main optimizer but solves a different task: comparing user-created saved plans instead of enumerating crop allocations automatically.

#### User Requirements addressed by the solution

It addresses UR-03, UR-14 and UR-15.

A farmer can compare adjustments such as different labour assumptions or fertilizer purchase quantities while retaining a record of the plan context.

#### Design Excellence/Contribution

- Compatible profiles are distinguished from non-comparable ones.
- Snapshots retain crop, district, season, irrigation, area, quantities and costs.
- The integration also retains model, supplier and working-day settings so reloaded plans preserve important calculation context.
- JSON export provides a portable research record.
- “Lowest cost among saved plans” is a bounded statement; it does not falsely claim a global optimum.

**Boundary:** Lower expenditure does not prove equal yield, crop safety or greater profit. Scenarios remain browser-local, and their prices retain the imported survey/placeholder meaning.

### 13.4 Leaf Disease Check

#### How the Solution will address the Sub-Problem

This component addresses SP-08 by offering an indicative assessment of a photograph for a supported crop.

The user selects Paddy, Manioc/Cassava or Tomato, then uploads or captures an image. The browser provides photo-quality hints and can downscale an image before upload. The backend applies the crop-specific model and returns the leading matches, probability scores and an acceptance/uncertainty result.

The supported class sets contain:

| Crop | Class count | Examples |
|---|---:|---|
| Paddy | 10 | Blast, brown spot, bacterial leaf problems, tungro and normal |
| Cassava | 5 | Bacterial blight, brown streak, green mottle, mosaic disease and healthy |
| Tomato | 10 | Early/late blight, bacterial spot, leaf mold, selected viral/pest classes and healthy |

“Disease check” is a convenient screen name. The class sets include healthy states and some pest-related damage; the model is not a comprehensive diagnosis of every crop problem.

The deployed paddy metadata identifies a MobileNet V3 Large image classifier with a replaced classification head. Crop-specific models are served through ONNX Runtime.

#### User Requirements addressed by the solution

This component addresses UR-13, UR-15 and UR-18.

It helps a farmer decide when a leaf image suggests a problem worth investigating and gives an officer an image-based starting point for a discussion.

#### Design Excellence/Contribution

**A separate model for the selected crop.** The user does not submit a tomato image to the paddy classifier simply because paddy was the original application focus.

**Practical image preparation.** Downscaling to a maximum side of 1,024 pixels with JPEG encoding reduces upload size. Quality hints flag small, blurred, dark or bright images, while making their warning-only role explicit.

**Uncertainty as an interface state.** A result below the configured threshold is marked “Not sure” rather than forced into a confident disease name.

**Threshold consistency.** The API now returns the actual threshold used for the decision. The gauge therefore shows the configured value, rather than falling back to an unrelated 60% marker. The integrated operating threshold is currently 80%.

**Close-up robustness research.** The paddy work includes a zoom-robust experiment intended to reduce errors when a user photographs only part of a leaf.

**Safer lifecycle behavior.** Selecting another crop or photograph clears the old result and cancels stale inference responses.

**Source-aware advice.** Available guidance retains its source/status and expert-review qualification. Image processing is in memory in the normal application path; uploaded farmer images are not intentionally saved as a photo archive.

#### Reported research results

These values are read from the partner's stored model metadata. They were not independently re-estimated for this document and do not establish performance on Sri Lankan farmer-phone photographs.

| Stored test split | Test images | Accuracy | Macro-F1 |
|---|---:|---:|---:|
| Paddy zoom-robust model, full images | 1,544 | 95.40% | 0.9549 |
| Cassava model | 3,210 | 84.45% | 0.7288 |
| Tomato model | 1,665 | 99.16% | 0.9915 |

The different accuracy and macro-F1 values for cassava are a reason to inspect class-level performance rather than relying on accuracy alone.

The paddy zoom report records a 60%-centre-crop macro-F1 improvement from 0.8255 to 0.9457 and a reduction in false-healthy close-up errors from 92 to 6 out of 1,297 diseased test images. This supports a specific robustness contribution on that experiment, not a universal field-safety claim.

**Boundaries:** Paddy's documented image source is from a region of India. Tomato performance on laboratory-style images does not establish field performance. Cassava and tomato remain experimental. A high model score is not a calibrated guarantee that the plant has the named disease, and a healthy-looking image does not establish that the whole crop is healthy.

### 13.5 Input Model Insights

#### How the Solution will address the Sub-Problem

This section supports SP-09 by exposing historical wage information, crop/target data coverage, model explanations and methodological limits.

#### User Requirements addressed by the solution

It addresses UR-03 and UR-15. Officers and researchers can inspect the evidence behind an estimate, while farmers can see why the system issues a low-data or extrapolation notice.

#### Design Excellence/Contribution

The page makes model limitations part of the application rather than leaving them only in a research notebook. Wage history is explicitly identified as the documented paddy series, even when another crop is selected, reducing the risk of implying a crop-specific wage history that does not exist.

The insights also support research honesty: the availability of an ensemble or neural network is not used as proof that it outperforms simpler methods.

**Evidence for Section 13:** [Integration specification](RESEARCH_INTEGRATION.md), [input forward-chaining table](research%20model/outputs/report/T2_inputs_paddy_v3_fc.md), [partner report assets](research%20model/outputs/report/README.md), [paddy metadata](research%20model/outputs/disease/zoom_out/paddy_meta.json), [cassava metadata](research%20model/outputs/disease/cassava_out/cassava_meta.json), [tomato metadata](research%20model/outputs/disease/tomato_out/tomato_meta.json), [zoom experiment](research%20model/outputs/disease/zoom_result.md).

## 14. Design Excellence of the Overall Solution

This section includes both the main project and the partner components. The overall contribution is the combination of useful decision workflows with clear boundaries between their underlying evidence.

### 14.1 A connected agricultural decision workflow

The design covers more of the decision sequence than an isolated cost model or disease screen:

~~~text
Understand the farm
→ investigate crops and calendar context
→ estimate cultivation expenditure
→ inspect physical inputs and labour
→ compare the available budget
→ examine land-allocation alternatives
→ explore market and logistics assumptions
→ inspect possible crop-health problems
→ review sources and preserve plans/reports
~~~

Users can access these features in one application. However, the system does not imply that a leaf result automatically recalculates yield or profit: that causal connection has not been validated.

### 14.2 Modularity without conflicting model meanings

The main cost model, retail price forecaster, knowledge tools, allocation engine and partner models have different responsibilities.

The partner's runtime is isolated in a private local worker. This avoids clashes between modules, model-loading code and working directories from the two original projects. The main API starts it when needed and forwards only a defined endpoint set.

This separation makes updates more manageable. Replacing a leaf classifier should not unexpectedly replace the cultivation cost model or change its accounting method.

### 14.3 Consistent calculations and contracts

Shared cost calculations improve agreement between the cost screen, profit calculations and agent answers. API contracts distinguish per-acre and whole-farm values, cash and economic amounts, model facts and scenario assumptions.

The integration also preserves image-upload boundaries, upstream error statuses and validation messages. The application can therefore report a real problem instead of presenting a successful-looking fabricated fallback.

### 14.4 Explainability at multiple levels

The solution provides several complementary explanations:

| Explanation level | Example |
|---|---|
| Model explanation | Cost drivers or available feature-attribution information |
| Accounting explanation | Labour, material and machinery allocation; seed/fertilizer/labour line items |
| Scenario explanation | How selling price, harvest, transport and loss affect net return |
| Source explanation | Calendar reference, survey row context or model evidence |
| Interaction explanation | Recognized farm details, missing inputs, loading and uncertainty states |

This is more useful than displaying a prediction alone.

### 14.5 Uncertainty-aware interaction

Uncertainty is not confined to one chart. The system distinguishes prediction ranges, low-data notices, stale forecasts, missing source information, experimental disease models and “Not sure” results.

Different uncertainties are not merged into one universal confidence score. A cost interval, a price interval and a disease probability score have different meanings.

### 14.6 Human-centred communication

The interface combines guided steps, maps, charts, short answers, expandable detail, local languages and optional audio. This gives users more than one way to understand a result.

The design intent is to reduce effort for both farmers and officers. Actual improvements in comprehension or task time still require a user study.

### 14.7 Evidence and provenance

The project retains source references, model identities, historical dates, prepared report references and evaluation artifacts. This supports the research requirement that claims can be traced to evidence.

The design also distinguishes absence of evidence from a negative recommendation. An unsupported survey combination does not become a statement that a crop is unsuitable.

### 14.8 Responsiveness and resource awareness

Feature pages and language catalogs are lazy-loaded. Input changes are debounced, stale simulation requests are cancelled, and model results can be cached or precomputed where appropriate.

Leaf images are resized before upload, and the local speech runtime supports compatible acceleration. These are practical steps toward usable response times, although model cold starts, phone capability and network conditions still matter.

### 14.9 Local control and proportionate data storage

Main plans, imported input scenarios and report drafts have distinct storage behavior. The application does not present browser-local saving as an account backup.

Normal leaf inference does not create a stored farmer-photo collection. Assistant questions and tool results can be logged locally for research, so research data retention still needs an explicit policy.

### 14.10 Research transparency

The overall design does not depend on claiming that every feature is fully validated. It makes room for:

- Baselines that may outperform a complex model on a target.
- Historical references that cannot certify future profit.
- Draft translations requiring native review.
- Source calendars requiring agronomic review.
- Integration tests that verify software behavior without proving model accuracy.

This distinction is part of design quality because it helps users interpret the system appropriately.

## 15. What is Unique in Your Solution

“Unique” is used here to identify the project's distinctive design and integration choices. A claim of being the first system in Sri Lanka or the world would require a structured literature and product review, which has not been performed for this document.

### 15.1 Distinctive contributions supported by the implementation

| Distinctive aspect | What the project does | Why it is valuable |
|---|---|---|
| A locally contextualized decision environment | Brings Sri Lankan cultivation records, retail market data, calendars and economic-centre logistics together. | Connects information that otherwise requires separate interpretation. |
| Two clearly separated cost perspectives | Supports whole-cultivation economic cost alongside detailed seed/fertilizer/labour expenditure. | Helps explain both broad planning and purchase/workforce needs without equating different totals. |
| A common cost engine behind conversational and form-based access | Supported agent cost answers use the calculator's shared calculation. | Reduces contradictory answers across screens. |
| Prediction followed by bounded action exploration | A cost estimate can lead to a land/budget allocation comparison. | Makes the prediction useful in a planning discussion. |
| Source-bound agricultural conversation | Combines registered knowledge retrieval, tool arithmetic, clarification and visible farm context. | Provides answers that can be checked against their evidence. |
| A visual calendar-to-plan journey | Organizes historical calendar material into stages, dates, quantities and a reviewable plan. | Makes dense source material easier to navigate. |
| Financial and physical resource views in one interface | Combines economic cost, cash needs, input quantities and worker calculations. | Helps users understand what a budget represents in practice. |
| Crop-health access within the planning environment | Adds crop-specific image models while retaining uncertainty and referral messages. | Extends the supported workflow without falsely treating an image score as a complete farm diagnosis. |
| Local-language and voice access to numerical tools | Uses one interface preference, editable speech transcripts and structured answer presentation. | Reduces dependence on English technical forms. |
| Provenance and abstention as design features | Retains source dates, unsupported combinations, missing values and uncertainty states. | Encourages appropriate use rather than confident-looking unsupported answers. |

### 15.2 Strongest defensible novelty statement

> Aswenna's distinctive contribution is the integration of Sri Lankan agricultural financial models, structured cultivation knowledge, bounded resource-allocation tools and crop-health features into a single, multilingual decision-support workflow. Its design combines conversational and visual access with traceable calculations, explicit uncertainty and source-aware limits.

This is stronger and more defensible than claiming that the individual use of ExtraTrees, a Transformer, an image classifier or a chatbot is itself new.

### 15.3 Research contributions versus enabling technologies

**Enabling technologies:** React, FastAPI, standard machine-learning algorithms, ONNX Runtime, speech recognition and browser storage.

**Project contributions:** How local data is harmonized; how units and accounting scopes are preserved; how the tools agree across interfaces; how source material becomes a usable plan; how the agent clarifies and grounds a response; and how different research components operate coherently in one application.

**Contributions still requiring stronger evaluation:** Improved farmer decision quality, time savings, real-world profitability, field disease performance, local-language comprehension and agronomic feasibility of suggested allocations.

## 16. Example end-to-end user journeys

### 16.1 Farmer planning before cultivation

1. A farmer selects their preferred interface language.
2. They enter the intended crop, district, season, irrigation and area.
3. The Cost Estimator returns the economic and approximate cash views.
4. The farmer inspects the range and asks the agent to explain an unfamiliar term.
5. They open the Input & Labour Planner to inspect the narrower seed/fertilizer/labour plan, explicitly checking that the farm profile matches.
6. They compare their available funds with the input budget view.
7. They use Farm Journey to inspect the available historical planting and operation references.
8. They ask for a separate-plot comparison if they want to investigate alternative uses of the land and budget.
9. Before buying inputs, they confirm current quantities, prices and agronomic suitability with local evidence and an officer.

The interface does not automatically assume that separately opened screens contain identical farm profiles. Users should check displayed context; shared arithmetic does not mean every page shares every input automatically.

### 16.2 Farmer comparing selling arrangements

1. The farmer inspects the relevant commodity's historical retail series and forecast dates.
2. They enter a current buyer or market quote if available.
3. They specify expected harvest and the transport scenario.
4. The calculator compares farm-gate and transported-market returns.
5. The farmer inspects the effects of payload, trips, fuel and losses.
6. They confirm the buyer's actual terms before treating the comparison as a transaction decision.

### 16.3 Farmer investigating a leaf problem

1. The farmer selects the crop in Leaf Disease Check.
2. They take or upload a clear leaf image.
3. The interface provides quality hints before inference.
4. The model returns possible matches or “Not sure,” using its actual operating threshold.
5. The farmer reviews any source-qualified guidance and consults an officer when needed.

The system does not automatically convert the image result into a chemical dosage, yield-loss percentage or revised profit estimate.

### 16.4 Agricultural officer preparing a report

1. The officer opens prepared cultivation report data.
2. They inspect the selected crop/location table and preserved source grid.
3. They edit recorded operation values and resolve missing costs.
4. They investigate flagged discrepancies against the original published references.
5. They preview the draft and save or export portable inputs.
6. They review final pagination and content before external publication.

## 17. Evaluation evidence and interpretation

### 17.1 Software verification already recorded

| Evidence | Recorded result | What it demonstrates |
|---|---|---|
| Main estimator versus supported agent cost path | 137/137 observed combinations matched in the documented sweep. | Engine agreement under the tested inputs. |
| Price agent versus price endpoint | 128/128 commodity/horizon combinations matched in the documented sweep. | Agreement of point, interval and date fields under those cases. |
| Developer-authored conversation regression | 31 scenarios containing 44 turns passed their predefined checks. | Routing, context, corrections and response behavior for scripted cases. |
| Integrated frontend suite after partner integration | 79 tests passed. | Covered frontend contracts and regressions. |
| Imported disease regression suite | 26 tests passed. | Covered disease API behavior and test cases. |
| New backend bridge suite | 4 tests passed. | Covered routing, response forwarding, multipart handling and missing-folder behavior. |
| Real imported-model checks | Tree, DL and ensemble inference ran; all three ONNX crop models completed inference. | Runtime availability and request/response integration. |
| Browser checks | Navigation, budget, temporary scenario save/compare/delete, insights, image upload and language/layout checks completed. | Tested UI workflows functioned in the development environment. |
| Build, lint and translation fidelity checks | Passed at the integration milestone. | Buildability, checked code rules and numeric/placeholder/unit fidelity in catalogs. |

The three current test suites total **109 tests**. This number is a software verification count, not 109 independent agricultural trials. The recorded image wiring checks used a synthetic fixture and therefore do not demonstrate disease recognition accuracy.

The older engine and conversation sweeps were performed at their documented milestones; they are not represented here as newly rerun experiments on every later code change.

### 17.2 Predictive performance must retain its evaluation context

The main cost source reports leave-one-season/year-out MAE of approximately LKR 22,822.02 and R² of 0.9329. The artifact review confirmed the deployed model identity, but did not reproduce those performance figures.

A leave-one-year-out design can train on years later than a held-out year. It should not automatically be described as a strictly forward-looking deployment test.

The price pipeline's historical benchmark tables should be cited with their model, horizon and split. The deployed artifact manifest identifies Lasso, AutoARIMA, CatBoost and Transformer at their respective horizons; older summary “best model” descriptions should not replace that deployment identity.

The partner's input forward-chaining evidence demonstrates why a headline “all models improved” claim would be inappropriate:

| Paddy target | Deployed-average MAE | Median-baseline MAE | Reported skill versus median |
|---|---:|---:|---:|
| Seed | 3.667 kg/acre | 3.828 kg/acre | +4.19% |
| Urea | 16.079 kg/acre | 19.237 kg/acre | +16.41% |
| TSP | 8.263 kg/acre | 7.785 kg/acre | -6.15% |
| MOP | 5.233 kg/acre | 5.471 kg/acre | +4.34% |
| Labour | 1.839 days/acre | 1.958 days/acre | +6.10% |

These are the partner's reported results for the table's forward-chaining samples. Of these targets, the displayed Urea confidence interval for improvement excludes zero; several others do not. The table should be cited in full when making statistical claims.

### 17.3 What the current evidence does not establish

It does not establish a guaranteed future profit, the universally best crop for a district, field-validated disease accuracy, farmer-language fluency, or an independently measured reduction in farmer decision time.

Those are separate research questions requiring suitable participants, data, baselines and evaluation protocols.

**Evidence:** [Engine alignment](ENGINE_ALIGNMENT_REPORT.md), [conversation handoff](REPORT_HANDOFF.md), [integration verification](RESEARCH_INTEGRATION.md), [model status](MODEL_STATUS.md), [partner input table](research%20model/outputs/report/T2_inputs_paddy_v3_fc.md).

## 18. Research boundaries and next validation steps

| Area | Current boundary | Recommended next evidence |
|---|---|---|
| Source calendars | Historical transcriptions and retained rates need review. | Crop-expert verification against original source images and current guidance. |
| Crop suitability | Survey presence is not a field-suitability certificate. | Soil, water, climate and local officer assessment with defined eligibility rules. |
| Price freshness | Stored origin and elapsed targets can be stale. | Updated market records, provenance checks and current buyer/supplier quotations. |
| Profit and allocation | Scenario arithmetic and historical objectives are not validated future outcomes. | Forward evaluation and field-relevant yields, quotes and resource constraints. |
| Physical resources | Allocation does not yet jointly constrain water and labour schedules. | Reviewed crop/resource coefficients and time-dependent feasibility constraints. |
| Disease assessment | Stored test splits do not establish local phone-photo performance. | Independently collected Sri Lankan field images with expert labels and subgroup analysis. |
| Sinhala/Tamil wording | Larger catalogs and speech need native review. | Agricultural vocabulary review, comprehension tasks and correction logs. |
| Voice recognition | Public-clip smoke tests do not represent farmer speech. | Speaker-separated recordings with accents, noise, code switching and critical-slot accuracy. |
| Usability | Design intent is not a measured usability improvement. | Farmer/officer task studies measuring completion, time, errors and understanding. |
| Deployment | A working development system is not a complete operational deployment. | Clean installation, capacity, phone/browser, connectivity, recovery and retention checks. |

### 18.1 Suggested evaluation questions

- Can farmers distinguish economic cost from immediate cash need after using the interface?
- Can officers trace an answer to the correct source and identify an unsupported request?
- Does answer-first presentation improve task completion time without hiding uncertainty?
- Does speech input preserve crop names, districts, acreage and money values?
- Do the allocation outputs satisfy both numerical constraints and locally reviewed agronomic constraints?
- What happens to disease performance under real lighting, backgrounds, phone cameras and unfamiliar varieties?
- Do users understand that a retail forecast is different from a buyer's offer?

These questions connect the design contributions to measurable research outcomes.

## 19. Report-ready contribution statements

### 19.1 How the overall solution addresses the sub-problems

> Aswenna addresses fragmented agricultural planning by bringing cultivation expenditure estimation, retail market forecasting, calendar-based guidance, profit scenarios, logistics and source-grounded conversational access into one application. The integrated partner components extend this workflow with input and labour estimates, budget checks, saved-plan comparisons and crop-specific leaf-image assessment. The solution enables farmers and officers to inspect related decisions in a common interface while preserving the different accounting scopes, evidence sources and uncertainty associated with each output.

### 19.2 User requirements addressed

> The solution supports context-specific planning inputs, understandable estimates, uncertainty displays, local-language interaction, editable voice transcription, source inspection and browser-local preservation of selected plans. It allows users to compare scenarios, investigate input budgets and review possible leaf problems without navigating separate project interfaces. Missing information and unsupported combinations are surfaced explicitly. These requirements are implemented to varying levels of coverage and remain subject to representative stakeholder acceptance testing.

### 19.3 Design excellence and contribution of the main project

> The main project's contribution lies in connecting financial prediction, temporal market evidence, structured crop-calendar guidance and deterministic planning tools through a shared decision-support architecture. A common cost calculation improves consistency between forms and conversational answers. Source-bound responses, unit-aware accounting and bounded optimization make the outputs inspectable. Guided visual stages, concise answers and optional language/voice access are designed to make the research outputs usable in farmer–officer discussions.

### 19.4 Design excellence of the partner contribution

> The partner's contribution adds a physical-resource view of the cultivation plan and a crop-specific visual assessment workflow. Input and wage models are linked to transparent purchase/workforce calculations, budget ranges and saved scenario comparisons. The leaf component combines model inference with image-quality hints, uncertainty thresholds and source-qualified guidance. The paddy zoom-robust experiment contributes evidence on a specific close-up failure mode, while the application retains the need for independent local field validation.

### 19.5 Design excellence of the integrated overall solution

> The overall solution demonstrates design excellence through coherent workflows, modular model integration, consistent numerical contracts, explicit evidence boundaries and multiple levels of explanation. The partner's models operate through the main application without replacing its navigation or conflicting with its cost and price engines. The interface presents assumptions and uncertainties as part of the user experience, supporting informed interpretation rather than unexplained automated decisions.

### 19.6 Distinctiveness statement

> The distinctive contribution is the combination of locally contextualized agricultural data, financial and physical resource views, source-grounded conversation, visual cultivation planning and crop-health access within one multilingual application. The research contribution is the integration and disciplined interpretation of these capabilities, rather than a claim that the underlying standard machine-learning algorithms are individually novel.

## 20. Glossary

| Term | Plain-language meaning |
|---|---|
| Economic cost | The cost including the assigned value of relevant resources even when no immediate cash payment occurs. |
| Imputed cost | An assigned cost for a resource such as unpaid family labour or owned land. |
| Cash cost | Money expected to be paid out, under the particular calculation's accounting rules. |
| Farm-gate price | The price a buyer pays for produce at the farm. |
| Retail price | The consumer-facing market price represented by the price dataset. |
| Forecast horizon | How many supported reporting steps ahead a prediction is made. |
| Prediction interval | A range constructed by a particular method to express predictive uncertainty; its nominal level needs empirical evaluation. |
| Extrapolation | Predicting outside the historical period or conditions used by a model. |
| Labour-day | One person's day of work; a volume of work rather than a count of people. |
| Worker requirement | The modeled minimum number of people needed to complete the work in the available days. |
| Deterministic calculation | A calculation that gives the same result for the same inputs and rules. |
| SHAP | A method for attributing a fitted model's output to its inputs; an attribution is not proof of causation. |
| Historical margin reference | A margin calculated from recorded historical yield, price and cost, not a future-profit prediction. |
| Separate-plot cultivation | Different crops occupying distinct portions of the land. |
| Intercropping | Crops grown together in an agronomic arrangement; this is not equivalent to dividing land into separate plots. |
| Macro-F1 | A classification measure that gives equal weight to each class's F1 score, useful when class sizes differ. |
| Abstention / “Not sure” | Declining to give a confident result when the required evidence or model score is insufficient. |
| ONNX | A model representation used here to run the exported image classifiers. |
| Local browser storage | Data kept in that browser on that device; it is not automatically a shared account backup. |

## 21. Evidence and implementation references

These references are local project evidence, not a substitute for an external literature review. Current deployment notes and code should take precedence over conflicting archived examples.

### Main project and current status

- [Root project overview](README.md)
- [Deployed models and uncertainty status](MODEL_STATUS.md)
- [Prediction-engine alignment audit](ENGINE_ALIGNMENT_REPORT.md)
- [Advice evidence audit](ADVICE_EVIDENCE_AUDIT.md)
- [Report-work milestone and conversation evidence](REPORT_HANDOFF.md)

### Financial models, calendars and agent

- [Cultivation cost research](COC%20folder/README.md)
- [Current shared cost implementation](profit_engine/cost_engine.py)
- [Retail price research](Price%20folder/veg_price_forecasting/README.md)
- [Profit, cost and transport formulas](profit_engine/README.md)
- [Unified API implementation](profit_engine/api.py)
- [Journey plan construction](profit_engine/frontend/src/services/journeyPlanner.js)
- [Farmer knowledge and source contracts](FARMER_KNOWLEDGE.md)
- [Agent implementation and release criteria](AGENT_COMPLETION.md)
- [Separate-plot resource planning](RESOURCE_PLANNING.md)

### Accessibility and reporting

- [Frontend language coverage and licensing notes](FRONTEND_LANGUAGES.md)
- [Voice input setup and evaluation approach](VOICE_INPUT.md)
- [Sinhala answer and read-aloud implementation](SINHALA_RESPONSES.md)
- [Cultivation report workspace](profit_engine/frontend/src/features/cocReports/README.md)

### Partner component and integration evidence

- [Integrated features, setup and verification](RESEARCH_INTEGRATION.md)
- [Main API bridge](profit_engine/research_api.py)
- [Imported feature UI](profit_engine/frontend/src/features/research)
- [Partner model API](research%20model/app.py)
- [Partner research table and figure documentation](research%20model/outputs/report/README.md)
- [Input target forward-chaining results](research%20model/outputs/report/T2_inputs_paddy_v3_fc.md)
- [Disease model lineage](research%20model/outputs/disease/model_versions.md)
- [Paddy zoom-robust experiment](research%20model/outputs/disease/zoom_result.md)
- [Paddy model metadata](research%20model/outputs/disease/zoom_out/paddy_meta.json)
- [Cassava model metadata](research%20model/outputs/disease/cassava_out/cassava_meta.json)
- [Tomato model metadata](research%20model/outputs/disease/tomato_out/tomato_meta.json)


