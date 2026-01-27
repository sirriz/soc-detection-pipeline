"""Tests for schemas and utilities."""

from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from soc_pipeline.schemas import Alert, Incident, NormalizedEvent, Rule, RuleMatch, SeverityLevel
from soc_pipeline.utils import (
    count_matches,
    ensure_path,
    format_timestamp,
    get_logger,
    safe_get,
    setup_logging,
    time_in_window,
)


class TestSeverityLevel:
    """Test SeverityLevel enum."""

    def test_severity_values(self):
        """Test all severity levels exist."""
        assert SeverityLevel.LOW.value == "low"
        assert SeverityLevel.MEDIUM.value == "medium"
        assert SeverityLevel.HIGH.value == "high"


class TestNormalizedEvent:
    """Test NormalizedEvent schema."""

    def test_minimal_event(self):
        """Test creating event with minimal fields."""
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
        )
        assert event.event_id is not None
        assert event.source == "test"
        assert event.host is None
        assert event.user is None

    def test_full_event(self):
        """Test creating event with all fields."""
        now = datetime.utcnow()
        event = NormalizedEvent(
            event_id="evt-001",
            event_time=now,
            host="WORKSTATION-01",
            user="admin",
            source="synthetic_windows",
            event_type="process_create",
            process_name="powershell.exe",
            process_id=1234,
            parent_process_name="explorer.exe",
            command_line="powershell.exe -enc JABhID...",
            src_ip="192.168.1.1",
            dest_ip="8.8.8.8",
            raw={"original": "data"},
        )
        assert event.event_id == "evt-001"
        assert event.host == "WORKSTATION-01"
        assert event.process_name == "powershell.exe"

    def test_event_validation(self):
        """Test event validation."""
        with pytest.raises(ValidationError):
            # Missing required fields
            NormalizedEvent()

    def test_event_json_schema(self):
        """Test event JSON schema generation."""
        schema = NormalizedEvent.model_json_schema()
        assert "properties" in schema
        assert "event_time" in schema["properties"]
        assert "host" in schema["properties"]


class TestRule:
    """Test Rule schema."""

    def test_minimal_rule(self):
        """Test creating rule with minimal fields."""
        rule = Rule(
            id="rule-001",
            title="Test Rule",
            description="A test rule",
            severity=SeverityLevel.HIGH,
            match=RuleMatch(event_type=["process_create"]),
        )
        assert rule.id == "rule-001"
        assert rule.enabled is True
        assert rule.mitre_techniques == []

    def test_full_rule(self):
        """Test creating rule with all fields."""
        rule = Rule(
            id="rule-001",
            title="Suspicious PowerShell",
            description="Detects encoded PowerShell",
            severity=SeverityLevel.HIGH,
            mitre_techniques=["T1086"],
            match=RuleMatch(
                event_type=["process_create"],
                contains={"command_line": ["-enc"]},
                equals={"process_name": ["powershell.exe"]},
            ),
            enabled=True,
        )
        assert len(rule.mitre_techniques) == 1
        assert rule.match.event_type == ["process_create"]

    def test_rule_match_criteria(self):
        """Test RuleMatch with various criteria."""
        match = RuleMatch(
            event_type=["auth", "process"],
            contains={"command_line": ["-enc", "Invoke-WebRequest"]},
            equals={"user": ["admin"]},
            regex={"src_ip": ["^192\\."]},
        )
        assert len(match.event_type) == 2
        assert len(match.contains["command_line"]) == 2


class TestAlert:
    """Test Alert schema."""

    def test_alert_creation(self):
        """Test creating an alert."""
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
        )
        alert = Alert(
            rule_id="rule-001",
            rule_title="Test Rule",
            severity=SeverityLevel.HIGH,
            event=event,
            score=85,
        )
        assert alert.alert_id is not None
        assert alert.rule_id == "rule-001"
        assert alert.score == 85

    def test_alert_score_validation(self):
        """Test alert score must be 0-100."""
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
        )
        with pytest.raises(ValidationError):
            Alert(
                rule_id="rule-001",
                rule_title="Test",
                severity=SeverityLevel.HIGH,
                event=event,
                score=150,  # Invalid
            )


class TestIncident:
    """Test Incident schema."""

    def test_incident_creation(self):
        """Test creating an incident."""
        now = datetime.utcnow()
        incident = Incident(
            rule_id="rule-001",
            rule_title="Test Rule",
            host="WORKSTATION-01",
            severity=SeverityLevel.HIGH,
            alert_count=5,
            first_seen=now,
            last_seen=now + timedelta(minutes=10),
        )
        assert incident.incident_id is not None
        assert incident.alert_count == 5
        assert incident.severity == SeverityLevel.HIGH


class TestLogging:
    """Test logging utilities."""

    def test_setup_logging(self):
        """Test logging setup."""
        logger = setup_logging(level="INFO")
        assert logger is not None
        assert logger.name == "soc_pipeline"

    def test_setup_logging_verbose(self):
        """Test logging setup with verbose mode."""
        logger = setup_logging(verbose=True)
        assert logger.level == 10  # DEBUG level

    def test_get_logger(self):
        """Test getting logger."""
        logger = get_logger("test_module")
        assert logger.name == "test_module"


class TestHelpers:
    """Test helper utilities."""

    def test_safe_get_simple(self):
        """Test safe_get with simple key."""
        data = {"user": "admin", "host": "server-01"}
        assert safe_get(data, "user") == "admin"
        assert safe_get(data, "missing") is None
        assert safe_get(data, "missing", "default") == "default"

    def test_safe_get_nested(self):
        """Test safe_get with dot notation."""
        data = {"user": {"name": "admin", "group": "admins"}}
        assert safe_get(data, "user.name") == "admin"
        assert safe_get(data, "user.missing") is None
        assert safe_get(data, "user.missing", "default") == "default"

    def test_format_timestamp(self):
        """Test timestamp formatting."""
        dt = datetime(2026, 1, 27, 10, 30, 0)
        formatted = format_timestamp(dt)
        assert "2026-01-27" in formatted
        assert "Z" in formatted

    def test_time_in_window(self):
        """Test time window checking."""
        window_start = datetime(2026, 1, 27, 10, 0, 0)
        event_inside = datetime(2026, 1, 27, 10, 30, 0)
        event_outside = datetime(2026, 1, 27, 11, 30, 0)

        assert time_in_window(event_inside, window_start, window_minutes=60) is True
        assert time_in_window(event_outside, window_start, window_minutes=60) is False

    def test_count_matches(self):
        """Test pattern matching."""
        text = "powershell.exe -enc Invoke-WebRequest"
        patterns = ["-enc", "Invoke-WebRequest"]
        assert count_matches(text, patterns) == 2

        assert count_matches("normal process", patterns) == 0
        assert count_matches("", patterns) == 0


class TestEnsurePath:
    """Test path utilities."""

    def test_ensure_dir(self, tmp_path):
        """Test ensuring directory creation."""
        test_dir = tmp_path / "test" / "nested" / "path"
        result = ensure_path(test_dir, is_dir=True)
        assert result.exists()
        assert result.is_dir()

    def test_ensure_file_parent(self, tmp_path):
        """Test ensuring file parent directory creation."""
        test_file = tmp_path / "test" / "nested" / "file.txt"
        result = ensure_path(test_file, is_dir=False)
        assert result.parent.exists()
        assert result.parent.is_dir()
