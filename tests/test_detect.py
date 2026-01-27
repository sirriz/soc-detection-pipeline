"""Tests for detection engine."""

from datetime import datetime

import pytest

from soc_pipeline.detect import DetectionEngine, RuleLoader, RuleMatcher
from soc_pipeline.schemas import NormalizedEvent, Rule, RuleMatch, SeverityLevel


class TestRuleLoader:
    """Test rule loading from YAML."""

    def test_load_rule_file_valid(self, tmp_path):
        """Test loading valid rule file."""
        rule_file = tmp_path / "test_rule.yaml"
        rule_yaml = """
id: test-001
title: Test Rule
description: A test detection rule
severity: high
mitre_techniques:
  - T1086
match:
  event_type:
    - process_create
  contains:
    command_line:
      - "-enc"
      - "Invoke-WebRequest"
  equals:
    process_name:
      - powershell.exe
"""
        rule_file.write_text(rule_yaml)

        rule = RuleLoader.load_rule_file(rule_file)
        assert rule.id == "test-001"
        assert rule.title == "Test Rule"
        assert rule.severity == SeverityLevel.HIGH
        assert "T1086" in rule.mitre_techniques

    def test_load_rule_missing_file(self, tmp_path):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError):
            RuleLoader.load_rule_file(tmp_path / "nonexistent.yaml")

    def test_load_rule_invalid_yaml(self, tmp_path):
        """Test error handling for invalid YAML."""
        rule_file = tmp_path / "invalid.yaml"
        rule_file.write_text("{ invalid: yaml: content }")

        with pytest.raises(Exception):  # yaml.YAMLError
            RuleLoader.load_rule_file(rule_file)

    def test_load_rule_missing_id(self, tmp_path):
        """Test error when rule is missing id."""
        rule_file = tmp_path / "no_id.yaml"
        rule_yaml = """
title: Missing ID Rule
severity: high
match:
  event_type:
    - process_create
"""
        rule_file.write_text(rule_yaml)

        with pytest.raises(ValueError, match="must have an 'id'"):
            RuleLoader.load_rule_file(rule_file)

    def test_load_rules_from_directory(self, tmp_path):
        """Test loading multiple rules from directory."""
        # Create rule files
        rule1 = tmp_path / "rule1.yaml"
        rule1.write_text(
            """
id: rule-001
title: Rule 1
description: First rule
severity: high
match:
  event_type:
    - process_create
"""
        )

        rule2 = tmp_path / "rule2.yaml"
        rule2.write_text(
            """
id: rule-002
title: Rule 2
description: Second rule
severity: medium
match:
  event_type:
    - auth
"""
        )

        rules = RuleLoader.load_rules_from_directory(tmp_path, recursive=False)
        assert len(rules) == 2
        assert rules[0].id in ["rule-001", "rule-002"]

    def test_load_rules_from_directory_nested(self, tmp_path):
        """Test loading rules from nested directories."""
        subdir = tmp_path / "nested"
        subdir.mkdir()

        rule_file = subdir / "nested_rule.yaml"
        rule_file.write_text(
            """
id: nested-rule
title: Nested Rule
severity: low
match:
  event_type:
    - network
"""
        )

        rules = RuleLoader.load_rules_from_directory(tmp_path, recursive=True)
        assert len(rules) == 1
        assert rules[0].id == "nested-rule"

    def test_load_rules_empty_directory(self, tmp_path):
        """Test loading from empty directory."""
        rules = RuleLoader.load_rules_from_directory(tmp_path)
        assert rules == []


class TestRuleMatcher:
    """Test rule matching logic."""

    def test_match_event_type_true(self):
        """Test event type matching when criteria matches."""
        rule_match = RuleMatch(event_type=["process_create", "auth"])
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
        )

        result = RuleMatcher.match_event_type(rule_match, event)
        assert result is True

    def test_match_event_type_false(self):
        """Test event type matching when criteria doesn't match."""
        rule_match = RuleMatch(event_type=["auth", "network"])
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
        )

        result = RuleMatcher.match_event_type(rule_match, event)
        assert result is False

    def test_match_event_type_none(self):
        """Test event type matching with no criteria."""
        rule_match = RuleMatch()
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="anything",
        )

        result = RuleMatcher.match_event_type(rule_match, event)
        assert result is True

    def test_match_contains_true(self):
        """Test contains matching when all patterns match."""
        rule_match = RuleMatch(
            contains={"command_line": ["-enc", "Invoke-WebRequest"]}
        )
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
            command_line="powershell.exe -enc JABhID...",
        )

        matched, fields = RuleMatcher.match_contains(rule_match, event)
        assert matched is True
        assert "command_line" in fields

    def test_match_contains_false(self):
        """Test contains matching when no patterns match."""
        rule_match = RuleMatch(contains={"command_line": ["-enc"]})
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
            command_line="normal.exe",
        )

        matched, fields = RuleMatcher.match_contains(rule_match, event)
        assert matched is False

    def test_match_equals_true(self):
        """Test equals matching when values match."""
        rule_match = RuleMatch(equals={"process_name": ["powershell.exe"]})
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
            process_name="powershell.exe",
        )

        matched, fields = RuleMatcher.match_equals(rule_match, event)
        assert matched is True

    def test_match_equals_false(self):
        """Test equals matching when values don't match."""
        rule_match = RuleMatch(equals={"process_name": ["powershell.exe"]})
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
            process_name="cmd.exe",
        )

        matched, fields = RuleMatcher.match_equals(rule_match, event)
        assert matched is False

    def test_match_regex_true(self):
        """Test regex matching when pattern matches."""
        rule_match = RuleMatch(regex={"src_ip": ["^192\\.168\\..*"]})
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="network",
            src_ip="192.168.1.100",
        )

        matched, fields = RuleMatcher.match_regex(rule_match, event)
        assert matched is True

    def test_match_regex_false(self):
        """Test regex matching when pattern doesn't match."""
        rule_match = RuleMatch(regex={"src_ip": ["^192\\.168\\..*"]})
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="network",
            src_ip="10.0.0.1",
        )

        matched, fields = RuleMatcher.match_regex(rule_match, event)
        assert matched is False

    def test_match_rule_complete(self):
        """Test complete rule matching with multiple criteria."""
        rule = Rule(
            id="test-001",
            title="Test Rule",
            description="Test",
            severity=SeverityLevel.HIGH,
            match=RuleMatch(
                event_type=["process_create"],
                contains={"command_line": ["-enc"]},
                equals={"process_name": ["powershell.exe"]},
            ),
        )
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
            process_name="powershell.exe",
            command_line="powershell.exe -enc JABhID...",
        )

        matched, fields = RuleMatcher.match_rule(rule, event)
        assert matched is True
        assert len(fields) > 0

    def test_match_rule_disabled(self):
        """Test that disabled rules don't match."""
        rule = Rule(
            id="test-001",
            title="Disabled Rule",
            description="Test",
            severity=SeverityLevel.HIGH,
            enabled=False,
            match=RuleMatch(event_type=["process_create"]),
        )
        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
        )

        matched, fields = RuleMatcher.match_rule(rule, event)
        assert matched is False


class TestDetectionEngine:
    """Test detection engine."""

    def test_engine_initialization(self):
        """Test engine initialization."""
        engine = DetectionEngine()
        assert engine.rules == []

    def test_engine_with_rules(self):
        """Test engine initialization with rules."""
        rule = Rule(
            id="test-001",
            title="Test",
            description="Test",
            severity=SeverityLevel.HIGH,
            match=RuleMatch(event_type=["process_create"]),
        )
        engine = DetectionEngine([rule])
        assert len(engine.rules) == 1

    def test_add_rule(self):
        """Test adding a single rule."""
        engine = DetectionEngine()
        rule = Rule(
            id="test-001",
            title="Test",
            description="Test",
            severity=SeverityLevel.HIGH,
            match=RuleMatch(event_type=["process_create"]),
        )
        engine.add_rule(rule)
        assert len(engine.rules) == 1

    def test_add_rules(self):
        """Test adding multiple rules."""
        engine = DetectionEngine()
        rules = [
            Rule(
                id="test-001",
                title="Test 1",
                description="Test",
                severity=SeverityLevel.HIGH,
                match=RuleMatch(event_type=["process_create"]),
            ),
            Rule(
                id="test-002",
                title="Test 2",
                description="Test",
                severity=SeverityLevel.MEDIUM,
                match=RuleMatch(event_type=["auth"]),
            ),
        ]
        engine.add_rules(rules)
        assert len(engine.rules) == 2

    def test_detect_single_match(self):
        """Test detection of single matching rule."""
        rule = Rule(
            id="test-001",
            title="Test Rule",
            description="Test",
            severity=SeverityLevel.HIGH,
            match=RuleMatch(
                event_type=["process_create"],
                equals={"process_name": ["powershell.exe"]},
            ),
        )
        engine = DetectionEngine([rule])

        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
            process_name="powershell.exe",
        )

        alerts = engine.detect(event)
        assert len(alerts) == 1
        assert alerts[0].rule_id == "test-001"

    def test_detect_no_match(self):
        """Test detection with no matching rules."""
        rule = Rule(
            id="test-001",
            title="Test Rule",
            description="Test",
            severity=SeverityLevel.HIGH,
            match=RuleMatch(event_type=["process_create"]),
        )
        engine = DetectionEngine([rule])

        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="auth",
        )

        alerts = engine.detect(event)
        assert len(alerts) == 0

    def test_detect_multiple_matches(self):
        """Test detection of multiple matching rules."""
        rules = [
            Rule(
                id="test-001",
                title="High Severity Rule",
                description="Test",
                severity=SeverityLevel.HIGH,
                match=RuleMatch(event_type=["process_create"]),
            ),
            Rule(
                id="test-002",
                title="Medium Severity Rule",
                description="Test",
                severity=SeverityLevel.MEDIUM,
                match=RuleMatch(
                    event_type=["process_create"],
                    equals={"process_name": ["powershell.exe"]},
                ),
            ),
        ]
        engine = DetectionEngine(rules)

        event = NormalizedEvent(
            event_time=datetime.utcnow(),
            source="test",
            event_type="process_create",
            process_name="powershell.exe",
        )

        alerts = engine.detect(event)
        assert len(alerts) == 2

    def test_detect_batch(self):
        """Test batch detection."""
        rule = Rule(
            id="test-001",
            title="Test Rule",
            description="Test",
            severity=SeverityLevel.HIGH,
            match=RuleMatch(event_type=["process_create"]),
        )
        engine = DetectionEngine([rule])

        events = [
            NormalizedEvent(
                event_time=datetime.utcnow(),
                source="test",
                event_type="process_create",
            ),
            NormalizedEvent(
                event_time=datetime.utcnow(),
                source="test",
                event_type="auth",
            ),
            NormalizedEvent(
                event_time=datetime.utcnow(),
                source="test",
                event_type="process_create",
            ),
        ]

        alerts = engine.detect_batch(events)
        assert len(alerts) == 2

    def test_rule_stats(self):
        """Test rule statistics."""
        rules = [
            Rule(
                id="test-001",
                title="High Rule",
                description="Test",
                severity=SeverityLevel.HIGH,
                match=RuleMatch(event_type=["process_create"]),
            ),
            Rule(
                id="test-002",
                title="Medium Rule",
                description="Test",
                severity=SeverityLevel.MEDIUM,
                match=RuleMatch(event_type=["auth"]),
            ),
            Rule(
                id="test-003",
                title="Low Rule",
                description="Test",
                severity=SeverityLevel.LOW,
                enabled=False,
                match=RuleMatch(event_type=["network"]),
            ),
        ]
        engine = DetectionEngine(rules)

        stats = engine.rule_stats()
        assert stats["total_rules"] == 3
        assert stats["enabled_rules"] == 2
        assert stats["disabled_rules"] == 1
        assert stats["by_severity"]["high"] == 1
        assert stats["by_severity"]["medium"] == 1
        assert stats["by_severity"]["low"] == 1
