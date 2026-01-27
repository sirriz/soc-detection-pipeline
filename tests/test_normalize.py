"""Tests for event normalization module."""

from datetime import datetime

import pytest

from soc_pipeline.normalize import (
    EventNormalizer,
    NormalizationEngine,
    SyntheticNetworkNormalizer,
    SyntheticWindowsNormalizer,
)
from soc_pipeline.schemas import NormalizedEvent


class TestSyntheticWindowsNormalizer:
    """Test Windows event normalization."""

    def setup_method(self):
        """Set up normalizer for each test."""
        self.normalizer = SyntheticWindowsNormalizer()

    def test_source_identifier(self):
        """Test source property."""
        assert self.normalizer.source == "synthetic_windows"

    def test_normalize_minimal_event(self):
        """Test normalizing minimal Windows event."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00",
            "event_type": "process_create",
        }

        event = self.normalizer.normalize(raw_event)
        assert event.event_id == "1"
        assert event.event_type == "process_create"
        assert event.source == "synthetic_windows"
        assert event.raw == raw_event

    def test_normalize_full_event(self):
        """Test normalizing full Windows event with all fields."""
        raw_event = {
            "event_id": "123",
            "event_time": "2026-01-27T10:30:00",
            "host": "WORKSTATION-01",
            "user": "admin",
            "event_type": "process_create",
            "process_name": "powershell.exe",
            "process_id": 1234,
            "parent_process_name": "explorer.exe",
            "parent_process_id": 999,
            "command_line": "powershell.exe -enc JABhID...",
        }

        event = self.normalizer.normalize(raw_event)
        assert event.host == "WORKSTATION-01"
        assert event.user == "admin"
        assert event.process_name == "powershell.exe"
        assert event.process_id == 1234
        assert event.command_line == "powershell.exe -enc JABhID..."

    def test_normalize_with_iso_date(self):
        """Test normalization with ISO format date."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00Z",
            "event_type": "auth",
        }

        event = self.normalizer.normalize(raw_event)
        assert isinstance(event.event_time, datetime)
        assert event.event_time.year == 2026

    def test_normalize_with_datetime_object(self):
        """Test normalization with datetime object."""
        now = datetime(2026, 1, 27, 10, 30, 0)
        raw_event = {
            "event_id": "1",
            "event_time": now,
            "event_type": "auth",
        }

        event = self.normalizer.normalize(raw_event)
        assert event.event_time == now

    def test_normalize_missing_event_time(self):
        """Test handling of missing event_time."""
        raw_event = {
            "event_id": "1",
            "event_type": "process_create",
        }

        event = self.normalizer.normalize(raw_event)
        assert isinstance(event.event_time, datetime)

    def test_normalize_graceful_fallback(self):
        """Test graceful handling of missing critical fields."""
        raw_event = {}

        event = self.normalizer.normalize(raw_event)
        assert event is not None
        assert isinstance(event, NormalizedEvent)
        assert event.source == "synthetic_windows"


class TestSyntheticNetworkNormalizer:
    """Test network event normalization."""

    def setup_method(self):
        """Set up normalizer for each test."""
        self.normalizer = SyntheticNetworkNormalizer()

    def test_source_identifier(self):
        """Test source property."""
        assert self.normalizer.source == "synthetic_network"

    def test_normalize_network_event(self):
        """Test normalizing network event."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00",
            "event_type": "network",
            "src_ip": "192.168.1.1",
            "dest_ip": "8.8.8.8",
            "src_port": 54321,
            "dest_port": 443,
            "protocol": "tcp",
        }

        event = self.normalizer.normalize(raw_event)
        assert event.src_ip == "192.168.1.1"
        assert event.dest_ip == "8.8.8.8"
        assert event.src_port == 54321
        assert event.dest_port == 443
        assert event.protocol == "tcp"

    def test_normalize_minimal_network_event(self):
        """Test normalizing minimal network event."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00",
            "event_type": "network",
        }

        event = self.normalizer.normalize(raw_event)
        assert event.src_ip is None
        assert event.dest_ip is None


class TestNormalizationEngine:
    """Test normalization engine."""

    def setup_method(self):
        """Set up engine for each test."""
        self.engine = NormalizationEngine()

    def test_engine_initialization(self):
        """Test engine starts with built-in normalizers."""
        sources = self.engine.available_sources()
        assert "synthetic_windows" in sources
        assert "synthetic_network" in sources

    def test_normalize_windows_event(self):
        """Test normalizing Windows event through engine."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00",
            "event_type": "process_create",
            "process_name": "powershell.exe",
        }

        event = self.engine.normalize(raw_event, source="synthetic_windows")
        assert event.source == "synthetic_windows"
        assert event.process_name == "powershell.exe"

    def test_normalize_network_event(self):
        """Test normalizing network event through engine."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00",
            "event_type": "network",
            "src_ip": "192.168.1.1",
            "dest_ip": "8.8.8.8",
        }

        event = self.engine.normalize(raw_event, source="synthetic_network")
        assert event.source == "synthetic_network"
        assert event.src_ip == "192.168.1.1"

    def test_normalize_auto_detect_source(self):
        """Test auto-detection of source from event."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00",
            "event_type": "process_create",
            "source": "synthetic_windows",
        }

        event = self.engine.normalize(raw_event)
        assert event.source == "synthetic_windows"

    def test_normalize_unknown_source_fallback(self):
        """Test fallback for unknown source."""
        raw_event = {
            "event_id": "1",
            "event_time": "2026-01-27T10:30:00",
            "event_type": "process_create",
        }

        # Should fall back to synthetic_windows
        event = self.engine.normalize(raw_event, source="unknown_source")
        assert event is not None

    def test_normalize_batch(self):
        """Test batch normalization."""
        raw_events = [
            {
                "event_id": "1",
                "event_time": "2026-01-27T10:30:00",
                "event_type": "process_create",
            },
            {
                "event_id": "2",
                "event_time": "2026-01-27T10:31:00",
                "event_type": "auth",
            },
        ]

        events = self.engine.normalize_batch(raw_events, source="synthetic_windows")
        assert len(events) == 2
        assert all(isinstance(e, NormalizedEvent) for e in events)

    def test_normalize_batch_with_errors(self):
        """Test batch normalization handles errors gracefully."""
        raw_events = [
            {
                "event_id": "1",
                "event_time": "2026-01-27T10:30:00",
                "event_type": "process_create",
            },
            None,  # This should be skipped
            {
                "event_id": "2",
                "event_time": "2026-01-27T10:31:00",
                "event_type": "auth",
            },
        ]

        # The None will cause an error, but batch should continue
        events = self.engine.normalize_batch(raw_events, source="synthetic_windows")
        assert len(events) == 2

    def test_register_custom_normalizer(self):
        """Test registering a custom normalizer."""

        class CustomNormalizer(EventNormalizer):
            def normalize(self, raw_event):
                return NormalizedEvent(
                    event_id="custom",
                    event_time=datetime.utcnow(),
                    source=self.source,
                    event_type="custom",
                )

            @property
            def source(self):
                return "custom_source"

        custom = CustomNormalizer()
        self.engine.register_normalizer(custom)

        sources = self.engine.available_sources()
        assert "custom_source" in sources

        raw_event = {"event_id": "1"}
        event = self.engine.normalize(raw_event, source="custom_source")
        assert event.source == "custom_source"
        assert event.event_id == "custom"

    def test_available_sources(self):
        """Test retrieving available sources."""
        sources = self.engine.available_sources()
        assert isinstance(sources, list)
        assert len(sources) >= 2


class TestNormalizationIntegration:
    """Integration tests for normalization."""

    def test_realistic_windows_event_pipeline(self):
        """Test realistic Windows event normalization."""
        engine = NormalizationEngine()

        raw_event = {
            "event_id": "4688",
            "event_time": "2026-01-27T14:35:22",
            "host": "WORKSTATION-01",
            "user": "admin",
            "event_type": "process_create",
            "process_name": "powershell.exe",
            "process_id": 2456,
            "parent_process_name": "explorer.exe",
            "parent_process_id": 512,
            "command_line": "powershell.exe -enc JABhAHIAaQBhAGIAbABlAD0AJwBwAGEAdABoAC8AdABvAC8AbQBhAGwAdwBhAHIAZQAnAA==",
        }

        event = engine.normalize(raw_event, source="synthetic_windows")

        # Assertions
        assert event.host == "WORKSTATION-01"
        assert event.user == "admin"
        assert event.process_name == "powershell.exe"
        assert event.command_line.startswith("powershell.exe -enc")
        assert event.source == "synthetic_windows"
        assert event.raw == raw_event

    def test_realistic_network_event_pipeline(self):
        """Test realistic network event normalization."""
        engine = NormalizationEngine()

        raw_event = {
            "event_id": "network-001",
            "event_time": "2026-01-27T14:35:22",
            "host": "WORKSTATION-01",
            "event_type": "network",
            "src_ip": "192.168.1.100",
            "dest_ip": "1.1.1.1",
            "src_port": 54321,
            "dest_port": 53,
            "protocol": "udp",
        }

        event = engine.normalize(raw_event, source="synthetic_network")

        # Assertions
        assert event.src_ip == "192.168.1.100"
        assert event.dest_ip == "1.1.1.1"
        assert event.dest_port == 53
        assert event.protocol == "udp"

    def test_batch_mixed_events(self):
        """Test batch normalization with mixed event types."""
        engine = NormalizationEngine()

        raw_events = [
            {
                "event_id": "1",
                "event_time": "2026-01-27T10:30:00",
                "event_type": "process_create",
                "process_name": "cmd.exe",
            },
            {
                "event_id": "2",
                "event_time": "2026-01-27T10:31:00",
                "event_type": "network",
                "src_ip": "192.168.1.1",
                "dest_ip": "8.8.8.8",
            },
        ]

        # Normalize all as synthetic_windows (will work for process, less ideal for network)
        events = engine.normalize_batch(raw_events, source="synthetic_windows")

        assert len(events) == 2
        assert events[0].process_name == "cmd.exe"
        assert events[1].event_type == "network"
