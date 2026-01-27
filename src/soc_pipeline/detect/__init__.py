"""Detection engine for SOC pipeline."""

import re
from pathlib import Path
from typing import Any, Optional

import yaml

from soc_pipeline.schemas import Alert, NormalizedEvent, Rule, RuleMatch, SeverityLevel
from soc_pipeline.utils import count_matches, get_logger, safe_get

logger = get_logger(__name__)


class RuleLoader:
    """Load and manage detection rules from YAML files."""

    @staticmethod
    def load_rule_file(file_path: str | Path) -> Rule:
        """Load a single rule from YAML file.

        Args:
            file_path: Path to YAML rule file

        Returns:
            Rule object

        Raises:
            FileNotFoundError: If file doesn't exist
            yaml.YAMLError: If YAML is invalid
            ValueError: If rule format is invalid
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Rule file not found: {file_path}")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                rule_data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise yaml.YAMLError(f"Invalid YAML in {file_path}: {e}") from e

        if not rule_data:
            raise ValueError(f"Rule file is empty: {file_path}")

        # Convert to Rule schema
        return RuleLoader._parse_rule_data(rule_data)

    @staticmethod
    def _parse_rule_data(rule_data: dict[str, Any]) -> Rule:
        """Parse rule data dictionary into Rule object.

        Args:
            rule_data: Dictionary with rule data

        Returns:
            Rule object

        Raises:
            ValueError: If required fields are missing
        """
        # Extract and validate required fields
        rule_id = rule_data.get("id")
        if not rule_id:
            raise ValueError("Rule must have an 'id' field")

        title = rule_data.get("title")
        if not title:
            raise ValueError("Rule must have a 'title' field")

        description = rule_data.get("description", "")
        severity_str = rule_data.get("severity", "medium").lower()
        mitre_techniques = rule_data.get("mitre_techniques", [])
        enabled = rule_data.get("enabled", True)

        # Parse severity
        try:
            severity = SeverityLevel(severity_str)
        except ValueError:
            raise ValueError(
                f"Invalid severity '{severity_str}'. Must be: {', '.join([s.value for s in SeverityLevel])}"
            )

        # Parse match criteria
        match_data = rule_data.get("match", {})
        if not match_data:
            raise ValueError("Rule must have a 'match' field with criteria")

        match = RuleMatch(
            event_type=match_data.get("event_type"),
            contains=match_data.get("contains"),
            equals=match_data.get("equals"),
            regex=match_data.get("regex"),
        )

        return Rule(
            id=rule_id,
            title=title,
            description=description,
            severity=severity,
            mitre_techniques=mitre_techniques,
            match=match,
            enabled=enabled,
        )

    @staticmethod
    def load_rules_from_directory(
        directory: str | Path, recursive: bool = True
    ) -> list[Rule]:
        """Load all rules from a directory.

        Args:
            directory: Path to directory containing YAML rule files
            recursive: If True, search subdirectories

        Returns:
            List of Rule objects

        Raises:
            FileNotFoundError: If directory doesn't exist
        """
        directory = Path(directory)

        if not directory.exists():
            raise FileNotFoundError(f"Rule directory not found: {directory}")

        rules = []
        error_count = 0

        # Find all YAML files
        pattern = "**/*.yaml" if recursive else "*.yaml"
        yaml_files = list(directory.glob(pattern))
        yaml_files.extend(directory.glob("**/*.yml" if recursive else "*.yml"))

        for yaml_file in yaml_files:
            try:
                rule = RuleLoader.load_rule_file(yaml_file)
                rules.append(rule)
                logger.debug(f"Loaded rule: {rule.id} from {yaml_file.name}")
            except (FileNotFoundError, yaml.YAMLError, ValueError) as e:
                error_count += 1
                logger.error(f"Error loading rule {yaml_file.name}: {e}")

        logger.info(f"Loaded {len(rules)} rules ({error_count} errors)")
        return rules


class RuleMatcher:
    """Match normalized events against detection rules."""

    @staticmethod
    def match_event_type(
        rule_match: RuleMatch, event: NormalizedEvent
    ) -> bool:
        """Check if event type matches rule criteria.

        Args:
            rule_match: Rule match criteria
            event: Normalized event

        Returns:
            True if event type matches
        """
        if not rule_match.event_type:
            return True

        return event.event_type in rule_match.event_type

    @staticmethod
    def match_contains(
        rule_match: RuleMatch, event: NormalizedEvent
    ) -> tuple[bool, dict[str, str]]:
        """Check if event fields contain any specified strings.

        Args:
            rule_match: Rule match criteria
            event: Normalized event

        Returns:
            Tuple of (matched: bool, matched_fields: dict)
        """
        if not rule_match.contains:
            return True, {}

        matched_fields = {}
        all_matched = True

        for field_name, patterns in rule_match.contains.items():
            field_value = safe_get(event.model_dump(), field_name)

            if not field_value:
                all_matched = False
                continue

            field_str = str(field_value).lower()
            matched = False

            for pattern in patterns:
                if pattern.lower() in field_str:
                    matched = True
                    matched_fields[field_name] = str(field_value)
                    break

            if not matched:
                all_matched = False

        return all_matched, matched_fields

    @staticmethod
    def match_equals(
        rule_match: RuleMatch, event: NormalizedEvent
    ) -> tuple[bool, dict[str, str]]:
        """Check if event fields match exact values.

        Args:
            rule_match: Rule match criteria
            event: Normalized event

        Returns:
            Tuple of (matched: bool, matched_fields: dict)
        """
        if not rule_match.equals:
            return True, {}

        matched_fields = {}
        all_matched = True

        for field_name, values in rule_match.equals.items():
            field_value = safe_get(event.model_dump(), field_name)

            if field_value is None:
                all_matched = False
                continue

            if str(field_value) in values:
                matched_fields[field_name] = str(field_value)
            else:
                all_matched = False

        return all_matched, matched_fields

    @staticmethod
    def match_regex(
        rule_match: RuleMatch, event: NormalizedEvent
    ) -> tuple[bool, dict[str, str]]:
        """Check if event fields match regex patterns.

        Args:
            rule_match: Rule match criteria
            event: Normalized event

        Returns:
            Tuple of (matched: bool, matched_fields: dict)
        """
        if not rule_match.regex:
            return True, {}

        matched_fields = {}
        all_matched = True

        for field_name, patterns in rule_match.regex.items():
            field_value = safe_get(event.model_dump(), field_name)

            if not field_value:
                all_matched = False
                continue

            field_str = str(field_value)
            matched = False

            for pattern in patterns:
                try:
                    if re.search(pattern, field_str):
                        matched = True
                        matched_fields[field_name] = field_str
                        break
                except re.error as e:
                    logger.warning(f"Invalid regex pattern '{pattern}': {e}")

            if not matched:
                all_matched = False

        return all_matched, matched_fields

    @staticmethod
    def match_rule(rule: Rule, event: NormalizedEvent) -> tuple[bool, dict[str, Any]]:
        """Check if event matches a rule.

        Args:
            rule: Detection rule
            event: Normalized event

        Returns:
            Tuple of (matched: bool, matched_fields: dict)
        """
        if not rule.enabled:
            return False, {}

        matched_fields = {}

        # Check event type
        if not RuleMatcher.match_event_type(rule.match, event):
            return False, matched_fields

        # Check contains criteria
        contains_match, contains_fields = RuleMatcher.match_contains(rule.match, event)
        if not contains_match:
            return False, matched_fields
        matched_fields.update(contains_fields)

        # Check equals criteria
        equals_match, equals_fields = RuleMatcher.match_equals(rule.match, event)
        if not equals_match:
            return False, matched_fields
        matched_fields.update(equals_fields)

        # Check regex criteria
        regex_match, regex_fields = RuleMatcher.match_regex(rule.match, event)
        if not regex_match:
            return False, matched_fields
        matched_fields.update(regex_fields)

        return True, matched_fields


class DetectionEngine:
    """Main detection engine."""

    def __init__(self, rules: Optional[list[Rule]] = None):
        """Initialize detection engine.

        Args:
            rules: List of rules to use (can be empty, add via add_rule())
        """
        self.rules = rules if rules else []

    def add_rule(self, rule: Rule) -> None:
        """Add a rule to the engine.

        Args:
            rule: Rule to add
        """
        self.rules.append(rule)
        logger.debug(f"Added rule: {rule.id}")

    def add_rules(self, rules: list[Rule]) -> None:
        """Add multiple rules to the engine.

        Args:
            rules: List of rules to add
        """
        self.rules.extend(rules)
        logger.debug(f"Added {len(rules)} rules")

    def detect(self, event: NormalizedEvent) -> list[Alert]:
        """Detect alerts for an event against all rules.

        Args:
            event: Normalized event

        Returns:
            List of Alert objects (empty if no matches)
        """
        alerts = []

        for rule in self.rules:
            matched, matched_fields = RuleMatcher.match_rule(rule, event)

            if matched:
                alert = Alert(
                    rule_id=rule.id,
                    rule_title=rule.title,
                    severity=rule.severity,
                    matched_fields=matched_fields,
                    event=event,
                )
                alerts.append(alert)
                logger.debug(f"Alert triggered: rule={rule.id}, event_id={event.event_id}")

        return alerts

    def detect_batch(self, events: list[NormalizedEvent]) -> list[Alert]:
        """Detect alerts for a batch of events.

        Args:
            events: List of normalized events

        Returns:
            List of Alert objects
        """
        all_alerts = []

        for event in events:
            alerts = self.detect(event)
            all_alerts.extend(alerts)

        logger.info(f"Detection complete: {len(all_alerts)} alerts from {len(events)} events")
        return all_alerts

    def rule_stats(self) -> dict[str, Any]:
        """Get statistics about loaded rules.

        Returns:
            Dictionary with rule statistics
        """
        severity_counts = {s.value: 0 for s in SeverityLevel}
        for rule in self.rules:
            severity_counts[rule.severity.value] += 1

        return {
            "total_rules": len(self.rules),
            "enabled_rules": sum(1 for r in self.rules if r.enabled),
            "disabled_rules": sum(1 for r in self.rules if not r.enabled),
            "by_severity": severity_counts,
        }


__all__ = [
    "RuleLoader",
    "RuleMatcher",
    "DetectionEngine",
]

