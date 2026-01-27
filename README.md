# SOC Detection Pipeline

A production-grade event ingestion, normalization, and detection system demonstrating core SOC engineering principles. Ingest raw security logs, normalize to a unified schema, apply configurable detection rules, and generate prioritized alerts with severity scoring.

## Overview

This project demonstrates:

- **Event Processing**: Ingest JSON/JSONL logs from multiple sources with auto-format detection
- **Schema Normalization**: Map heterogeneous events to a unified NormalizedEvent schema via pluggable normalizers
- **Detection Engine**: Apply YAML-based detection rules with flexible matching criteria (exact, substring, regex, event-type classification)
- **Severity Scoring**: Convert rule severity to numeric scores (0-100) with dynamic boost factors for privileged users, suspicious patterns, and repeated detections
- **Alert Generation**: Create actionable alerts with matched field tracking and root cause correlation
- **Incident Grouping**: Correlate related alerts into incidents by rule, host, and time window
- **Reporting**: Generate JSONL alert feeds, Markdown incident reports, and metrics summaries
- **CLI Automation**: End-to-end pipeline execution via Typer CLI with Rich terminal output

## Quick Start

```bash
# Clone and navigate
git clone https://github.com/sirriz/soc-detection-pipeline.git
cd soc-detection-pipeline

# Install dependencies
pip install -r requirements.txt

# Run the pipeline
python -m soc_pipeline.cli run \
  --dataset datasets/synthetic \
  --rules rules/ \
  --output outputs/

# View alerts and reports
cat outputs/alerts/alerts.jsonl
cat outputs/reports/metrics_summary.md
```

## Architecture

The pipeline consists of 5 modular stages:

### 1. Ingestion
Load raw events from JSON/JSONL files with automatic format detection and validation.

- **load_json_file()**: Parse JSON list files with structure validation
- **load_jsonl_file()**: Parse JSONL (one JSON object per line) with empty-line tolerance
- **load_dataset()**: Recursive directory scanning with glob pattern matching and deduplication
- **load_events()**: Auto-detect format or use explicit specification

### 2. Normalization
Map heterogeneous raw events to a unified `NormalizedEvent` schema via pluggable normalizers.

**Built-in Normalizers:**
- `SyntheticWindowsNormalizer`: Maps Windows process creation events
- `SyntheticNetworkNormalizer`: Maps network flow/connection events

**Extensibility:** Create custom normalizers by inheriting `EventNormalizer` ABC and implementing `normalize()` method. Register via `NormalizationEngine.register_normalizer()`.

**Key Features:**
- ISO 8601 datetime parsing with automatic timezone handling
- Graceful fallback for missing fields (→ None instead of exceptions)
- Error logging with detailed context for triage

### 3. Detection
Load YAML-based detection rules and match normalized events against configurable criteria.

**Rule Format (Sigma-inspired YAML):**
```yaml
- id: RULE_001
  title: Suspicious Process
  description: Detects suspicious command-line execution
  severity: high
  mitre_techniques: [T1059]
  match:
    event_type: [process_creation]
    contains:
      command_line: [powershell, cmd.exe]
    equals:
      user: Administrator
    regex:
      command_line: '(\bwget\b|\bcurl\b).*https?://'
```

**Matching Criteria:**
- `event_type`: List of required event types (OR logic)
- `contains`: Substring matching (case-insensitive)
- `equals`: Exact value matching (case-insensitive)
- `regex`: Regular expression patterns with exception handling

All criteria must match (AND logic) for alert generation.

### 4. Scoring
Convert rule severity levels to numeric scores (0-100) with configurable boost factors.

**Base Scores:**
- Low: 30
- Medium: 60
- High: 85

**Boost Factors (cumulative):**
- Repeated hits within analysis window: +5 per occurrence
- Privileged user (admin/system): +10
- Suspicious parent-child process relationship: +10
- Rare command-line pattern: +5

Final score capped at 100.

### 5. Reporting
Generate alerting and reporting outputs:

- **Alert Feed**: `outputs/alerts/alerts.jsonl` (one JSON alert per line)
- **Incident Reports**: `outputs/reports/{incident_id}/report.md` (Markdown with triage context)
- **Metrics Summary**: `outputs/reports/metrics_summary.md` (aggregated statistics and KPIs)

## Data Model

### Core Schemas (Pydantic)

**NormalizedEvent**
```python
event_id: str
event_time: datetime
host: str
user: str
source: str  # windows, network, etc.
event_type: str  # process_creation, network_connection, etc.
process_name: str | None
parent_process_name: str | None
command_line: str | None
src_ip: str | None
dest_ip: str | None
src_port: int | None
dest_port: int | None
protocol: str | None
raw: dict  # Original event payload
```

**Alert**
```python
alert_id: str
rule_id: str
rule_title: str
severity: SeverityLevel (low|medium|high)
matched_fields: dict  # Which fields triggered the match
event: NormalizedEvent
created_at: datetime
score: int (0-100)  # Calculated via ScoringEngine
```

**Incident**
```python
incident_id: str
rule_id: str
rule_title: str
host: str
severity: SeverityLevel
alert_count: int
first_seen: datetime
last_seen: datetime
alerts: list[Alert]
```

## Configuration

### Rule Directories
Place YAML rule files in `rules/{category}/` subdirectories:
- `rules/windows/` — Windows-specific detection rules
- `rules/network/` — Network anomaly rules
- `rules/identity/` — Identity/authentication rules

Rules are loaded recursively with directory structure preserved for organization.

### Environment Variables
- `SOC_PIPELINE_LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)
- `SOC_PIPELINE_VERBOSE`: Enable verbose output (true/false)

### CLI Options
```
soc-pipeline run [OPTIONS]

Options:
  --dataset PATH              Input dataset path (required)
  --rules PATH                Rules directory path (required)
  --output PATH               Output directory (default: outputs/)
  --format TEXT              Input format: json, jsonl, auto (default: auto)
  --normalize-source TEXT    Override source detection
  --verbose                  Enable debug logging
```

## Testing

Comprehensive unit tests with pytest (104 tests total, 100% passing):

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test module
python -m pytest tests/test_detect.py -v

# Run with coverage
python -m pytest tests/ --cov=src/soc_pipeline --cov-report=html
```

**Test Coverage:**
- Schemas: 21 tests (validation, serialization, defaults)
- Ingestion: 34 tests (JSON/JSONL loading, format detection, error handling)
- Normalization: 22 tests (normalizer behavior, batch processing, extensibility)
- Detection: 27 tests (rule loading, pattern matching, batch detection)
- Scoring: (in development)
- Reporting: (in development)

## Code Quality

- **Type Hints**: Full Python type annotations throughout
- **Pydantic**: All data validated through Pydantic v2 schemas
- **Logging**: Structured logging with module-level loggers via `get_logger(__name__)`
- **Error Handling**: Graceful fallbacks and detailed error messages
- **Modularity**: Each stage independently testable and extensible

## Dependencies

- **Python 3.11+** (tested on 3.13.7)
- **pydantic** ≥2.7.0 (schema validation)
- **typer** ≥0.12.0 (CLI framework)
- **rich** ≥13.7.0 (terminal output formatting)
- **pyyaml** ≥6.0 (rule file parsing)
- **pytest** ≥9.0.2 (testing, dev-only)

## Project Structure

```
soc-detection-pipeline/
├── src/soc_pipeline/
│   ├── __init__.py
│   ├── cli.py                    # Typer CLI (in development)
│   ├── schemas.py                # Pydantic models
│   ├── detect/
│   │   └── __init__.py           # RuleLoader, RuleMatcher, DetectionEngine
│   ├── ingest/
│   │   └── __init__.py           # JSON/JSONL loading functions
│   ├── normalize/
│   │   └── __init__.py           # EventNormalizer ABC, engines
│   ├── score/
│   │   └── __init__.py           # ScoringEngine (in development)
│   ├── report/
│   │   └── __init__.py           # AlertWriter, IncidentGrouper, reporting
│   └── utils/
│       ├── __init__.py
│       ├── logging.py            # setup_logging(), get_logger()
│       └── helpers.py            # Utility functions
├── tests/
│   ├── test_schemas.py           # Schema validation (21 tests)
│   ├── test_ingest.py            # Ingestion (34 tests)
│   ├── test_normalize.py         # Normalization (22 tests)
│   ├── test_detect.py            # Detection (27 tests)
│   ├── test_score.py             # Scoring (in development)
│   └── test_report.py            # Reporting (in development)
├── rules/
│   ├── windows/                  # Windows detection rules
│   ├── network/                  # Network detection rules
│   └── identity/                 # Identity detection rules
├── datasets/
│   └── synthetic/                # Sample event data
├── outputs/
│   ├── alerts/                   # Generated alert JSONL
│   └── reports/                  # Generated Markdown reports
├── docs/
│   ├── architecture.md
│   ├── data_model.md
│   ├── detection_rules.md
│   ├── testing.md
│   └── diagrams/
├── pyproject.toml
├── requirements.txt
├── README.md                     # This file
├── CHANGELOG.md
├── LICENSE
└── SECURITY.md
```

## Development Roadmap

**Completed:**
- ✅ Step A: Schemas & utilities
- ✅ Step B: JSON/JSONL ingestion with format auto-detection
- ✅ Step C: Event normalization with pluggable normalizers
- ✅ Step D: YAML rule loading and detection matching

**In Development:**
- ⏳ Step E: Severity scoring with boost factors
- ⏳ Step F: Alert and incident reporting
- ⏳ Step G: CLI with Typer and Rich output

## Use Cases

### Synthetic Data Analysis
Process sample event logs to identify suspicious patterns and test detection rules in isolation.

### Detection Rule Development
Develop and validate detection rules before deploying to production SIEM systems (Sentinel, Splunk, etc.).

### Log Processing Automation
Implement event normalization and scoring logic transferable to cloud SIEM platforms.

### Alert Prioritization
Demonstrate severity assessment and alert ranking principles used in SOC triage workflows.

## Limitations

This project uses synthetic data by design (appropriate for public portfolio use). Production environments would integrate:

- **Live SIEM Data**: Sentinel, Splunk, Elasticsearch, Datadog
- **Actual EDR Logs**: CrowdStrike, Defender, SentinelOne
- **Ticketing Integration**: JIRA, ServiceNow, Zendesk
- **Threat Intelligence Feeds**: AbuseIPDB, Shodan, custom feeds
- **24/7 Automation**: Scheduled execution, webhook triggers, escalation workflows

This project demonstrates architecture and thinking patterns; production adds infrastructure and integrations.

## Portfolio Value

This project demonstrates:

- **Detection Engineering**: Rule development, pattern matching, baseline anomaly detection, attack-to-rule mapping
- **Data Engineering**: Event ingestion, schema normalization, format-agnostic processing
- **Software Engineering**: Modular architecture, testability, extensibility, type safety
- **Security Operations**: Triage logic, severity assessment, alert prioritization, incident correlation
- **Documentation**: Architecture documentation, inline code documentation, user guides

## Security & Licensing

- **Data**: Only synthetic sample data included (safe for public use)
- **Secrets**: No credentials, API keys, or sensitive information included
- **License**: MIT 2026

See [SECURITY.md](SECURITY.md) for vulnerability reporting details.

## Author

**Shaheer Rizwan**  
[GitHub](https://github.com/sirriz) · [LinkedIn](https://www.linkedin.com/in/shaheer-rizwan-aa16a7286)
