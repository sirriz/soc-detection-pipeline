# Portfolio Case Study: SOC Detection Pipeline

## Why I built it

I wanted a project that forced me to think beyond a single SIEM query or isolated alert. The goal was to model the full path from raw security telemetry to something an analyst could actually triage: ingest events, normalise inconsistent fields, apply detection logic, prioritise the resulting alerts, group related activity and produce useful investigation context.

The project uses synthetic data deliberately so the repository can stay public without exposing real customer, employee or organisational telemetry.

## Security problem

Security teams receive events from many different sources and schemas. Before detection logic becomes useful, the data needs to be consistently represented and the alert needs enough context for a person to make a decision.

This project breaks that problem into five stages:

1. **Ingestion** - load JSON/JSONL events from multiple sources.
2. **Normalisation** - convert source-specific fields into a common event model.
3. **Detection** - apply YAML-based, Sigma-inspired matching logic.
4. **Scoring and correlation** - prioritise alerts using severity and contextual factors, then group related activity.
5. **Reporting** - produce analyst-friendly alert and incident outputs.

## Architecture

```text
Synthetic Windows / Network Events
              |
              v
          Ingestion
              |
              v
        Normalisation
              |
              v
       Detection Rules
              |
              v
     Scoring / Correlation
              |
              v
   Alerts + Incident Reports
```

The normalised schema includes common investigation fields such as host, user, process, parent process, command line, source/destination IPs and event type. Keeping the detection engine separate from ingestion and normalisation also makes it easier to test each stage independently.

## Example detection workflow

One example is suspicious command-line execution:

```text
Raw process event
  -> normalised process_creation event
  -> YAML rule matches PowerShell / command-line characteristics
  -> severity is assigned
  -> contextual factors such as privileged user or repeated activity can raise priority
  -> alert is written with the fields that caused the match
  -> related alerts can be grouped into an incident for analyst review
```

The important learning for me was that a detection rule is only one part of the workflow. A useful alert also needs context, sensible prioritisation, false-positive handling and documentation that helps the next person understand why it fired.

## What I implemented

- JSON and JSONL ingestion with validation and format detection.
- Pluggable normalisers for Windows and network-style synthetic telemetry.
- A unified Pydantic event schema.
- YAML-based detection rules supporting exact, substring and regex matching.
- MITRE ATT&CK technique references inside rules.
- Alert severity/scoring concepts and contextual boost factors.
- Incident grouping and reporting structure.
- Unit tests across schema validation, ingestion, normalisation and detection logic.
- Documentation for architecture, data model, detection rules and testing.

## What I would change in a real environment

A production implementation would need controls and integrations that are intentionally outside the scope of this public lab, including:

- live telemetry from SIEM/EDR/cloud sources;
- authentication, secrets management and service identities;
- ticketing/case-management integration;
- change control and peer review for detection rules;
- baselining using real organisational behaviour;
- formal false-positive tuning and detection-quality metrics;
- threat-intelligence feeds and enrichment;
- monitoring of the pipeline itself;
- retention, privacy and data-governance requirements.

## What this project demonstrates

For me, the value of the project is less about claiming production SOC experience and more about demonstrating the underlying workflow and engineering thinking:

- security-event triage;
- log normalisation;
- detection logic;
- alert prioritisation;
- incident correlation;
- analyst-focused documentation;
- Python software engineering and testing.

It also gives me a practical base for discussing how SIEM and EDR data moves from raw telemetry into an investigation, while being clear that enterprise-scale tooling and operating procedures are something I am continuing to develop.
