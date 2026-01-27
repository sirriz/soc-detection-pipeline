"""Pydantic schemas for SOC detection pipeline."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class SeverityLevel(str, Enum):
    """Severity levels for alerts and rules."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class NormalizedEvent(BaseModel):
    """Normalized event model across all data sources."""

    event_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique event ID")
    event_time: datetime = Field(description="Event timestamp")
    host: Optional[str] = Field(None, description="Hostname/computer name")
    user: Optional[str] = Field(None, description="Username")
    source: str = Field(description="Data source name (e.g., 'synthetic_windows')")
    event_type: str = Field(description="Event category (e.g., 'process_create', 'auth', 'network')")

    # Process-related fields (optional)
    process_name: Optional[str] = Field(None, description="Process executable name")
    process_id: Optional[int] = Field(None, description="Process ID")
    parent_process_name: Optional[str] = Field(None, description="Parent process executable name")
    parent_process_id: Optional[int] = Field(None, description="Parent process ID")
    command_line: Optional[str] = Field(None, description="Full command line")

    # Network-related fields (optional)
    src_ip: Optional[str] = Field(None, description="Source IP address")
    dest_ip: Optional[str] = Field(None, description="Destination IP address")
    src_port: Optional[int] = Field(None, description="Source port")
    dest_port: Optional[int] = Field(None, description="Destination port")
    protocol: Optional[str] = Field(None, description="Network protocol (e.g., 'tcp', 'udp')")

    # Raw event payload (for traceability)
    raw: dict[str, Any] = Field(default_factory=dict, description="Original event payload")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "event_id": "evt-12345",
                "event_time": "2026-01-27T10:30:00Z",
                "host": "WORKSTATION-01",
                "user": "admin",
                "source": "synthetic_windows",
                "event_type": "process_create",
                "process_name": "powershell.exe",
                "process_id": 1234,
                "parent_process_name": "explorer.exe",
                "command_line": "powershell.exe -enc JABhID...",
                "raw": {},
            }
        }


class RuleMatch(BaseModel):
    """Rule matching criteria."""

    event_type: Optional[list[str]] = Field(None, description="Match on event type(s)")
    contains: Optional[dict[str, list[str]]] = Field(
        None, description="Match if field contains any of the strings"
    )
    equals: Optional[dict[str, list[str]]] = Field(None, description="Match if field equals any value")
    regex: Optional[dict[str, list[str]]] = Field(None, description="Match if field matches regex pattern")


class Rule(BaseModel):
    """Detection rule (Sigma-inspired YAML format)."""

    id: str = Field(description="Unique rule ID")
    title: str = Field(description="Rule title")
    description: str = Field(description="Rule description")
    severity: SeverityLevel = Field(description="Severity level")
    mitre_techniques: list[str] = Field(
        default_factory=list, description="MITRE ATT&CK techniques (e.g., ['T1086', 'T1027'])"
    )
    match: RuleMatch = Field(description="Match criteria")
    enabled: bool = Field(default=True, description="Whether the rule is enabled")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "id": "rule-001",
                "title": "Suspicious PowerShell Encoding",
                "description": "Detects PowerShell with encoded command",
                "severity": "high",
                "mitre_techniques": ["T1086"],
                "match": {
                    "event_type": ["process_create"],
                    "contains": {"command_line": ["-enc", "Invoke-WebRequest"]},
                    "equals": {"process_name": ["powershell.exe"]},
                },
            }
        }


class Alert(BaseModel):
    """Alert generated when a rule matches."""

    alert_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique alert ID")
    rule_id: str = Field(description="Matched rule ID")
    rule_title: str = Field(description="Matched rule title")
    severity: SeverityLevel = Field(description="Alert severity")
    matched_fields: dict[str, Any] = Field(
        default_factory=dict, description="Fields that matched the rule"
    )
    event: NormalizedEvent = Field(description="The event that triggered the alert")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Alert creation time")
    score: Optional[int] = Field(None, ge=0, le=100, description="Alert severity score (0-100)")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "alert_id": "alert-12345",
                "rule_id": "rule-001",
                "rule_title": "Suspicious PowerShell Encoding",
                "severity": "high",
                "matched_fields": {"command_line": "-enc", "process_name": "powershell.exe"},
                "created_at": "2026-01-27T10:30:00Z",
                "score": 85,
            }
        }


class Incident(BaseModel):
    """Grouped incident from related alerts."""

    incident_id: str = Field(default_factory=lambda: str(uuid4()), description="Unique incident ID")
    rule_id: str = Field(description="Primary rule ID")
    rule_title: str = Field(description="Primary rule title")
    host: Optional[str] = Field(None, description="Primary host affected")
    severity: SeverityLevel = Field(description="Highest severity in incident")
    alert_count: int = Field(description="Number of alerts in incident")
    first_seen: datetime = Field(description="First alert timestamp")
    last_seen: datetime = Field(description="Last alert timestamp")
    alerts: list[Alert] = Field(default_factory=list, description="Associated alerts")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Incident creation time")

    class Config:
        """Pydantic config."""

        json_schema_extra = {
            "example": {
                "incident_id": "incident-001",
                "rule_id": "rule-001",
                "rule_title": "Suspicious PowerShell Encoding",
                "host": "WORKSTATION-01",
                "severity": "high",
                "alert_count": 3,
                "first_seen": "2026-01-27T10:30:00Z",
                "last_seen": "2026-01-27T10:35:00Z",
                "alerts": [],
            }
        }
