# TacticsCopilot

Evidence-grounded multimodal tactical analysis from football event data.

A HOWEST University of Applied Sciences Generative AI project (2026-2027)
by **Hadi Hleihel** and **Hamzzah Kattan**.

## Purpose and status

Event statistics describe what happened in a match but give limited insight into
spatial structure, spacing and defensive transitions. TacticsCopilot aims to turn
structured football evidence into tactical explanations supported by measurements,
visual context and relevant literature.

**The application is under development.** A minimal Python interface retrieves
2022 World Cup match metadata, nested events and event-associated 360 records,
with validated joins and explicit missing frames. Setup, offline tests and the
two-match smoke check are documented in [docs/data_interface.md](docs/data_interface.md).
The tactical analysis and application components have not been implemented.

## Planned approach

- A ReAct agent to select tools and assemble evidence-grounded answers.
- Model Context Protocol (MCP) tools for data access and tactical analysis.
- Retrieval-augmented generation (RAG) over appropriately licensed literature.
- A multimodal vision-language model (VLM) to interpret rendered tactical storyboards.
- Deterministic geometry for exact spatial measurements; the VLM will not estimate
  numerical geometry.

Evaluation is planned to compare deterministic, text-only and multimodal approaches.
The intended analysis concerns historical matches, visible players and observed
patterns; it will not establish causality or provide continuous player tracking.

## Proposed data and attribution

The proposed dataset is **StatsBomb Open Data for the 2022 FIFA World Cup**:
event logs and available event-associated 360 freeze frames for selected matches.
Availability of the necessary event and 360 data will constrain supported analyses.

Data source: **StatsBomb** ([StatsBomb Open Data](https://github.com/statsbomb/open-data)).
Any future use, analysis and visualisation must comply with the applicable
StatsBomb Open Data agreement and attribution requirements. Raw StatsBomb data
is not included in this repository and must not be committed.

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch ownership and review rules.
