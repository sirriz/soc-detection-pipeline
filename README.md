# SOC Detection Pipeline

A local SOC-style detection pipeline that ingests logs, normalizes them, runs detection rules, scores severity, and outputs alerts + incident-ready reports.

## Goals
- Ingest sample JSON logs (synthetic dataset)
- Normalize into a common schema
- Apply rule-based detections (YAML, Sigma-inspired)
- Severity scoring and alert enrichment
- Generate outputs: JSONL alerts + Markdown incident reports + metrics summaries

## Quick Start (to be implemented)
\\\powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -U pip
pip install -e .
soc-pipeline --help
\\\

## Repo Map
- \src/soc_pipeline\: pipeline modules + CLI
- \ules/\: detection rules (YAML)
- \datasets/\: synthetic logs for demos/tests
- \docs/\: architecture, data model, scoring model, testing notes
- \outputs/\: generated artifacts (gitignored except samples if needed)

> Public repo note: use synthetic/redacted data only.
