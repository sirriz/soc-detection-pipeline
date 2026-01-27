"""Tests for data ingestion module."""

import json
from pathlib import Path

import pytest

from soc_pipeline.ingest import load_dataset, load_events, load_json_file, load_jsonl_file


class TestLoadJsonFile:
    """Test JSON file loading."""

    def test_load_valid_json(self, tmp_path):
        """Test loading valid JSON file."""
        json_file = tmp_path / "events.json"
        events = [
            {"event_id": "1", "event_type": "process_create"},
            {"event_id": "2", "event_type": "auth"},
        ]
        json_file.write_text(json.dumps(events))

        result = load_json_file(json_file)
        assert len(result) == 2
        assert result[0]["event_id"] == "1"

    def test_load_empty_json(self, tmp_path):
        """Test loading empty JSON list."""
        json_file = tmp_path / "empty.json"
        json_file.write_text("[]")

        result = load_json_file(json_file)
        assert result == []

    def test_load_nonexistent_file(self, tmp_path):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError):
            load_json_file(tmp_path / "nonexistent.json")

    def test_load_invalid_json(self, tmp_path):
        """Test error handling for invalid JSON."""
        json_file = tmp_path / "invalid.json"
        json_file.write_text("{ invalid json }")

        with pytest.raises(json.JSONDecodeError):
            load_json_file(json_file)

    def test_load_json_not_list(self, tmp_path):
        """Test error when JSON is not a list."""
        json_file = tmp_path / "dict.json"
        json_file.write_text('{"key": "value"}')

        with pytest.raises(ValueError, match="must contain a list"):
            load_json_file(json_file)

    def test_load_large_json(self, tmp_path):
        """Test loading large JSON file."""
        json_file = tmp_path / "large.json"
        events = [{"event_id": str(i), "value": i} for i in range(1000)]
        json_file.write_text(json.dumps(events))

        result = load_json_file(json_file)
        assert len(result) == 1000


class TestLoadJsonlFile:
    """Test JSONL file loading."""

    def test_load_valid_jsonl(self, tmp_path):
        """Test loading valid JSONL file."""
        jsonl_file = tmp_path / "events.jsonl"
        lines = [
            '{"event_id": "1", "event_type": "process_create"}',
            '{"event_id": "2", "event_type": "auth"}',
        ]
        jsonl_file.write_text("\n".join(lines))

        result = load_jsonl_file(jsonl_file)
        assert len(result) == 2
        assert result[0]["event_id"] == "1"

    def test_load_jsonl_with_empty_lines(self, tmp_path):
        """Test JSONL file with empty lines."""
        jsonl_file = tmp_path / "events.jsonl"
        lines = [
            '{"event_id": "1"}',
            "",
            '{"event_id": "2"}',
            "",
        ]
        jsonl_file.write_text("\n".join(lines))

        result = load_jsonl_file(jsonl_file)
        assert len(result) == 2

    def test_load_jsonl_with_whitespace(self, tmp_path):
        """Test JSONL file with whitespace lines."""
        jsonl_file = tmp_path / "events.jsonl"
        lines = [
            '{"event_id": "1"}',
            "   ",
            '{"event_id": "2"}',
        ]
        jsonl_file.write_text("\n".join(lines))

        result = load_jsonl_file(jsonl_file)
        assert len(result) == 2

    def test_load_empty_jsonl(self, tmp_path):
        """Test loading empty JSONL file."""
        jsonl_file = tmp_path / "empty.jsonl"
        jsonl_file.write_text("")

        result = load_jsonl_file(jsonl_file)
        assert result == []

    def test_load_jsonl_nonexistent_file(self, tmp_path):
        """Test error handling for missing JSONL file."""
        with pytest.raises(FileNotFoundError):
            load_jsonl_file(tmp_path / "nonexistent.jsonl")

    def test_load_jsonl_invalid_line(self, tmp_path):
        """Test error handling for invalid JSON line."""
        jsonl_file = tmp_path / "invalid.jsonl"
        lines = [
            '{"event_id": "1"}',
            "{ invalid json }",
        ]
        jsonl_file.write_text("\n".join(lines))

        with pytest.raises(json.JSONDecodeError):
            load_jsonl_file(jsonl_file)

    def test_load_jsonl_non_dict_lines(self, tmp_path):
        """Test JSONL with non-dict JSON objects."""
        jsonl_file = tmp_path / "mixed.jsonl"
        lines = [
            '{"event_id": "1"}',
            '"string value"',
            '{"event_id": "2"}',
        ]
        jsonl_file.write_text("\n".join(lines))

        result = load_jsonl_file(jsonl_file)
        assert len(result) == 2  # String should be skipped
        assert result[0]["event_id"] == "1"

    def test_load_large_jsonl(self, tmp_path):
        """Test loading large JSONL file."""
        jsonl_file = tmp_path / "large.jsonl"
        lines = [json.dumps({"event_id": str(i), "value": i}) for i in range(1000)]
        jsonl_file.write_text("\n".join(lines))

        result = load_jsonl_file(jsonl_file)
        assert len(result) == 1000


class TestLoadEvents:
    """Test generic event loading."""

    def test_load_json_explicit_format(self, tmp_path):
        """Test loading JSON with explicit format."""
        json_file = tmp_path / "events.json"
        events = [{"event_id": "1"}]
        json_file.write_text(json.dumps(events))

        result = load_events(json_file, format="json")
        assert len(result) == 1

    def test_load_jsonl_explicit_format(self, tmp_path):
        """Test loading JSONL with explicit format."""
        jsonl_file = tmp_path / "events.jsonl"
        jsonl_file.write_text('{"event_id": "1"}')

        result = load_events(jsonl_file, format="jsonl")
        assert len(result) == 1

    def test_load_auto_detect_json(self, tmp_path):
        """Test auto-detection of JSON format."""
        json_file = tmp_path / "events.json"
        events = [{"event_id": "1"}]
        json_file.write_text(json.dumps(events))

        result = load_events(json_file)
        assert len(result) == 1

    def test_load_auto_detect_jsonl(self, tmp_path):
        """Test auto-detection of JSONL format."""
        jsonl_file = tmp_path / "events.jsonl"
        jsonl_file.write_text('{"event_id": "1"}')

        result = load_events(jsonl_file)
        assert len(result) == 1

    def test_load_unknown_extension(self, tmp_path):
        """Test error with unknown extension."""
        unknown_file = tmp_path / "events.txt"
        unknown_file.write_text('{"event_id": "1"}')

        with pytest.raises(ValueError, match="Cannot auto-detect format"):
            load_events(unknown_file)

    def test_load_unsupported_format(self, tmp_path):
        """Test error with unsupported format."""
        json_file = tmp_path / "events.json"
        json_file.write_text("[]")

        with pytest.raises(ValueError, match="Unsupported format"):
            load_events(json_file, format="xml")

    def test_load_nonexistent_file(self, tmp_path):
        """Test error for missing file."""
        with pytest.raises(FileNotFoundError):
            load_events(tmp_path / "nonexistent.json")


class TestLoadDataset:
    """Test dataset directory loading."""

    def test_load_dataset_json_files(self, tmp_path):
        """Test loading all JSON files from directory."""
        (tmp_path / "events1.json").write_text(json.dumps([{"id": "1"}]))
        (tmp_path / "events2.json").write_text(json.dumps([{"id": "2"}, {"id": "3"}]))

        result = load_dataset(tmp_path)
        assert len(result) == 3

    def test_load_dataset_jsonl_files(self, tmp_path):
        """Test loading all JSONL files from directory."""
        (tmp_path / "events1.jsonl").write_text('{"id": "1"}\n{"id": "2"}')
        (tmp_path / "events2.jsonl").write_text('{"id": "3"}')

        result = load_dataset(tmp_path)
        assert len(result) == 3

    def test_load_dataset_mixed_formats(self, tmp_path):
        """Test loading mixed JSON and JSONL files."""
        (tmp_path / "events1.json").write_text(json.dumps([{"id": "1"}]))
        (tmp_path / "events2.jsonl").write_text('{"id": "2"}')

        result = load_dataset(tmp_path)
        assert len(result) == 2

    def test_load_dataset_with_subdirs(self, tmp_path):
        """Test loading from subdirectories."""
        subdir = tmp_path / "events"
        subdir.mkdir()
        (subdir / "data.json").write_text(json.dumps([{"id": "1"}]))

        result = load_dataset(tmp_path)
        assert len(result) == 1

    def test_load_dataset_format_json_only(self, tmp_path):
        """Test loading only JSON format."""
        (tmp_path / "events1.json").write_text(json.dumps([{"id": "1"}]))
        (tmp_path / "events2.jsonl").write_text('{"id": "2"}')

        result = load_dataset(tmp_path, format="json")
        assert len(result) == 1

    def test_load_dataset_format_jsonl_only(self, tmp_path):
        """Test loading only JSONL format."""
        (tmp_path / "events1.json").write_text(json.dumps([{"id": "1"}]))
        (tmp_path / "events2.jsonl").write_text('{"id": "2"}')

        result = load_dataset(tmp_path, format="jsonl")
        assert len(result) == 1

    def test_load_dataset_nonexistent_dir(self, tmp_path):
        """Test error for missing directory."""
        with pytest.raises(FileNotFoundError):
            load_dataset(tmp_path / "nonexistent")

    def test_load_dataset_file_not_dir(self, tmp_path):
        """Test error when path is a file."""
        json_file = tmp_path / "events.json"
        json_file.write_text("[]")

        with pytest.raises(ValueError, match="not a directory"):
            load_dataset(json_file)

    def test_load_dataset_empty_dir(self, tmp_path):
        """Test loading from empty directory."""
        result = load_dataset(tmp_path)
        assert result == []

    def test_load_dataset_with_errors(self, tmp_path, caplog):
        """Test handling of invalid files in dataset."""
        (tmp_path / "valid.json").write_text(json.dumps([{"id": "1"}]))
        (tmp_path / "invalid.json").write_text("{ invalid json }")

        result = load_dataset(tmp_path)
        # Should load valid file and skip invalid
        assert len(result) == 1

    def test_load_dataset_pattern_matching(self, tmp_path):
        """Test pattern matching for file selection."""
        (tmp_path / "events_1.json").write_text(json.dumps([{"id": "1"}]))
        (tmp_path / "events_2.json").write_text(json.dumps([{"id": "2"}]))
        (tmp_path / "alerts.json").write_text(json.dumps([{"id": "3"}]))

        result = load_dataset(tmp_path, pattern="events*")
        assert len(result) == 2


class TestIngestIntegration:
    """Integration tests for ingestion."""

    def test_realistic_windows_events(self, tmp_path):
        """Test loading realistic Windows event data."""
        events = [
            {
                "event_id": "1",
                "event_type": "process_create",
                "host": "WORKSTATION-01",
                "process_name": "powershell.exe",
                "command_line": "powershell.exe -enc JABhID...",
            },
            {
                "event_id": "2",
                "event_type": "auth",
                "host": "WORKSTATION-01",
                "user": "admin",
            },
        ]
        json_file = tmp_path / "windows_events.json"
        json_file.write_text(json.dumps(events))

        result = load_events(json_file)
        assert len(result) == 2
        assert result[0]["event_type"] == "process_create"
        assert result[1]["event_type"] == "auth"

    def test_realistic_network_events(self, tmp_path):
        """Test loading realistic network event data."""
        jsonl_file = tmp_path / "network_events.jsonl"
        lines = [
            '{"event_id": "1", "event_type": "network", "src_ip": "192.168.1.1", "dest_ip": "8.8.8.8"}',
            '{"event_id": "2", "event_type": "network", "src_ip": "192.168.1.2", "dest_ip": "1.1.1.1"}',
        ]
        jsonl_file.write_text("\n".join(lines))

        result = load_events(jsonl_file)
        assert len(result) == 2
        assert result[0]["src_ip"] == "192.168.1.1"
