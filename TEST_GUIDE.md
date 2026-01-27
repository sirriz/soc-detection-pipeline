# Test Suite Documentation Guide

**Project**: SOC Detection Pipeline  
**Total Tests**: 105  
**Success Rate**: 100% ✅  
**Execution Time**: 0.41 seconds  

---

## Overview

This document explains what each test does and why it's important. Tests are organized by stage of the pipeline.

---

## Stage A: Schemas & Utilities (21 tests)

### TestSeverityLevel (1 test)
- **test_severity_values**: Verifies severity enum has all required levels (low, medium, high)
  - ✅ Tests enum values are correctly defined
  - ✅ Ensures severity constants are available

### TestNormalizedEvent (4 tests)
- **test_minimal_event**: Creates event with only required fields
  - ✅ Tests minimum viable event creation
  - ✅ Verifies optional fields default to None
  
- **test_full_event**: Creates event with all possible fields
  - ✅ Tests full field population
  - ✅ Verifies all fields are captured correctly
  
- **test_event_validation**: Tests Pydantic validation
  - ✅ Ensures invalid data is rejected
  - ✅ Verifies type checking works
  
- **test_event_json_schema**: Tests JSON schema generation
  - ✅ Verifies schema is valid JSON Schema
  - ✅ Ensures serialization works

### TestRule (3 tests)
- **test_minimal_rule**: Creates rule with required fields only
  - ✅ Tests minimum rule structure
  
- **test_full_rule**: Creates rule with all optional fields
  - ✅ Tests complete rule definition
  
- **test_rule_match_criteria**: Tests rule matching configuration
  - ✅ Verifies rule criteria types are valid

### TestAlert (2 tests)
- **test_alert_creation**: Creates alert from rule match
  - ✅ Tests alert generation
  - ✅ Verifies alert fields populated
  
- **test_alert_score_validation**: Tests score field constraints
  - ✅ Verifies score is 0-100 range

### TestIncident (1 test)
- **test_incident_creation**: Creates incident from grouped alerts
  - ✅ Tests incident grouping
  - ✅ Verifies incident structure

### TestLogging (3 tests)
- **test_setup_logging**: Initializes logging system
  - ✅ Tests logging setup works
  
- **test_setup_logging_verbose**: Initializes with debug logging
  - ✅ Tests verbose mode
  
- **test_get_logger**: Gets logger instance
  - ✅ Tests logger retrieval

### TestHelpers (5 tests)
- **test_safe_get_simple**: Safely access dict values
  - ✅ Tests simple key access
  - ✅ Tests missing key returns None
  
- **test_safe_get_nested**: Safely access nested dict values
  - ✅ Tests nested key access (e.g., "a.b.c")
  - ✅ Tests missing nested keys
  
- **test_format_timestamp**: Format datetime to ISO string
  - ✅ Tests ISO 8601 formatting
  
- **test_time_in_window**: Check if event is in time window
  - ✅ Tests time window logic
  - ✅ Tests events before/after window
  
- **test_count_matches**: Count matching items
  - ✅ Tests counting logic

### TestEnsurePath (2 tests)
- **test_ensure_dir**: Create directory if missing
  - ✅ Tests directory creation
  - ✅ Tests idempotency (safe to call multiple times)
  
- **test_ensure_file_parent**: Ensure file's parent directory exists
  - ✅ Tests parent directory creation

---

## Stage B: Ingestion (34 tests)

### TestLoadJsonFile (6 tests)
- **test_load_valid_json**: Load valid JSON array file
  - ✅ Tests JSON parsing
  - ✅ Verifies events are extracted
  
- **test_load_empty_json**: Load empty JSON array
  - ✅ Tests edge case (empty file)
  
- **test_load_nonexistent_file**: Attempt to load missing file
  - ✅ Tests error handling
  - ✅ Verifies FileNotFoundError raised
  
- **test_load_invalid_json**: Load malformed JSON
  - ✅ Tests error handling for bad JSON
  - ✅ Verifies JSONDecodeError raised
  
- **test_load_json_not_list**: Load JSON that's not a list
  - ✅ Tests validation (must be list)
  - ✅ Verifies ValueError raised
  
- **test_load_large_json**: Load 1000+ events
  - ✅ Tests performance
  - ✅ Verifies no memory issues

### TestLoadJsonlFile (8 tests)
- **test_load_valid_jsonl**: Load valid JSONL (one object per line)
  - ✅ Tests JSONL parsing
  
- **test_load_jsonl_with_empty_lines**: Load JSONL with blank lines
  - ✅ Tests robustness (skip empty lines)
  
- **test_load_jsonl_with_whitespace**: Load JSONL with whitespace-only lines
  - ✅ Tests whitespace handling
  
- **test_load_empty_jsonl**: Load empty JSONL file
  - ✅ Tests edge case
  
- **test_load_jsonl_nonexistent_file**: Load missing file
  - ✅ Tests error handling
  
- **test_load_jsonl_invalid_line**: Load JSONL with invalid JSON line
  - ✅ Tests error handling for bad line
  
- **test_load_jsonl_non_dict_lines**: Load JSONL where line isn't a dict
  - ✅ Tests validation (each line must be dict)
  
- **test_load_large_jsonl**: Load 1000+ line JSONL
  - ✅ Tests performance

### TestLoadEvents (7 tests)
- **test_load_json_explicit_format**: Load JSON with explicit format
  - ✅ Tests explicit format selection
  
- **test_load_jsonl_explicit_format**: Load JSONL with explicit format
  - ✅ Tests explicit JSONL format
  
- **test_load_auto_detect_json**: Auto-detect JSON format
  - ✅ Tests auto-detection (.json extension)
  
- **test_load_auto_detect_jsonl**: Auto-detect JSONL format
  - ✅ Tests auto-detection (.jsonl extension)
  
- **test_load_unknown_extension**: Load file with unknown extension
  - ✅ Tests error handling for unknown type
  
- **test_load_unsupported_format**: Try to load with unsupported format
  - ✅ Tests error handling for bad format string
  
- **test_load_nonexistent_file**: Load missing file
  - ✅ Tests FileNotFoundError

### TestLoadDataset (11 tests)
- **test_load_dataset_json_files**: Load directory with JSON files
  - ✅ Tests recursive directory loading
  
- **test_load_dataset_jsonl_files**: Load directory with JSONL files
  - ✅ Tests JSONL directory loading
  
- **test_load_dataset_mixed_formats**: Load directory with mixed JSON/JSONL
  - ✅ Tests mixed format handling
  
- **test_load_dataset_with_subdirs**: Load nested subdirectories
  - ✅ Tests recursive subdirectory scanning
  
- **test_load_dataset_format_json_only**: Load only JSON files (ignore JSONL)
  - ✅ Tests format filtering
  
- **test_load_dataset_format_jsonl_only**: Load only JSONL files
  - ✅ Tests format filtering
  
- **test_load_dataset_nonexistent_dir**: Load missing directory
  - ✅ Tests error handling
  
- **test_load_dataset_file_not_dir**: Pass file instead of directory
  - ✅ Tests error handling
  
- **test_load_dataset_empty_dir**: Load empty directory
  - ✅ Tests edge case
  
- **test_load_dataset_with_errors**: Load directory with corrupt files
  - ✅ Tests graceful error handling
  - ✅ Tests partial success (load what you can)
  
- **test_load_dataset_pattern_matching**: Load with pattern matching
  - ✅ Tests file pattern filtering

### TestIngestIntegration (2 tests)
- **test_realistic_windows_events**: Load realistic Windows event data
  - ✅ Tests real-world scenario
  
- **test_realistic_network_events**: Load realistic network event data
  - ✅ Tests real-world scenario

---

## Stage C: Normalization (22 tests)

### TestSyntheticWindowsNormalizer (7 tests)
- **test_source_identifier**: Verify source ID
  - ✅ Tests normalizer identifies as "synthetic_windows"
  
- **test_normalize_minimal_event**: Normalize minimal Windows event
  - ✅ Tests basic normalization
  
- **test_normalize_full_event**: Normalize complete Windows event
  - ✅ Tests all fields processed
  
- **test_normalize_with_iso_date**: Parse ISO 8601 timestamp
  - ✅ Tests datetime parsing
  
- **test_normalize_with_datetime_object**: Accept datetime object
  - ✅ Tests Python datetime object
  
- **test_normalize_missing_event_time**: Handle missing timestamp
  - ✅ Tests graceful fallback to current time
  
- **test_normalize_graceful_fallback**: Handle missing/invalid fields
  - ✅ Tests robustness

### TestSyntheticNetworkNormalizer (3 tests)
- **test_source_identifier**: Verify source ID
  - ✅ Tests normalizer identifies as "synthetic_network"
  
- **test_normalize_network_event**: Normalize network flow event
  - ✅ Tests network normalization
  
- **test_normalize_minimal_network_event**: Normalize minimal network event
  - ✅ Tests minimum fields

### TestNormalizationEngine (9 tests)
- **test_engine_initialization**: Initialize normalization engine
  - ✅ Tests engine setup
  
- **test_normalize_windows_event**: Engine auto-detects Windows events
  - ✅ Tests auto-detection
  
- **test_normalize_network_event**: Engine auto-detects network events
  - ✅ Tests auto-detection
  
- **test_normalize_auto_detect_source**: Auto-detect from raw event
  - ✅ Tests source field detection
  
- **test_normalize_unknown_source_fallback**: Handle unknown source
  - ✅ Tests graceful handling
  
- **test_normalize_batch**: Normalize multiple events
  - ✅ Tests batch processing
  
- **test_normalize_batch_with_errors**: Batch with some bad events
  - ✅ Tests partial success
  - ✅ Tests error reporting
  
- **test_register_custom_normalizer**: Register custom normalizer
  - ✅ Tests pluggable architecture
  
- **test_available_sources**: List available normalizers
  - ✅ Tests source discovery

### TestNormalizationIntegration (3 tests)
- **test_realistic_windows_event_pipeline**: Full Windows normalization
  - ✅ Tests end-to-end pipeline
  
- **test_realistic_network_event_pipeline**: Full network normalization
  - ✅ Tests end-to-end pipeline
  
- **test_batch_mixed_events**: Process mixed event types
  - ✅ Tests heterogeneous batch

---

## Stage D: Detection (27 tests)

### TestRuleLoader (7 tests)
- **test_load_rule_file_valid**: Load single YAML rule file
  - ✅ Tests YAML parsing
  - ✅ Tests rule validation
  
- **test_load_rule_missing_file**: Load missing rule file
  - ✅ Tests error handling
  
- **test_load_rule_invalid_yaml**: Load malformed YAML
  - ✅ Tests YAML parsing error
  
- **test_load_rule_missing_id**: Load rule without required ID
  - ✅ Tests validation
  
- **test_load_rules_from_directory**: Load all rules from directory
  - ✅ Tests recursive directory scanning
  
- **test_load_rules_from_directory_nested**: Load from nested directories
  - ✅ Tests deep recursion
  
- **test_load_rules_empty_directory**: Load from empty directory
  - ✅ Tests edge case

### TestRuleMatcher (11 tests)
- **test_match_event_type_true**: Event type matches rule
  - ✅ Tests event_type matching
  
- **test_match_event_type_false**: Event type doesn't match
  - ✅ Tests negative case
  
- **test_match_event_type_none**: Rule has no event_type criteria
  - ✅ Tests optional criteria
  
- **test_match_contains_true**: Field contains pattern
  - ✅ Tests substring matching
  - ✅ Tests case-insensitive
  
- **test_match_contains_false**: Field doesn't contain pattern
  - ✅ Tests negative case
  
- **test_match_equals_true**: Field equals value
  - ✅ Tests exact matching
  
- **test_match_equals_false**: Field doesn't equal value
  - ✅ Tests negative case
  
- **test_match_regex_true**: Field matches regex
  - ✅ Tests regex pattern matching
  
- **test_match_regex_false**: Field doesn't match regex
  - ✅ Tests negative case
  
- **test_match_rule_complete**: Complete rule match (all criteria)
  - ✅ Tests AND logic (all must match)
  
- **test_match_rule_disabled**: Disabled rule is skipped
  - ✅ Tests rule enable/disable

### TestDetectionEngine (9 tests)
- **test_engine_initialization**: Initialize detection engine
  - ✅ Tests engine setup
  
- **test_engine_with_rules**: Initialize engine with rules
  - ✅ Tests rule loading
  
- **test_add_rule**: Add single rule to engine
  - ✅ Tests rule addition
  
- **test_add_rules**: Add multiple rules
  - ✅ Tests batch rule addition
  
- **test_detect_single_match**: Detect one matching alert
  - ✅ Tests single detection
  
- **test_detect_no_match**: No rules match event
  - ✅ Tests negative case
  
- **test_detect_multiple_matches**: One event matches multiple rules
  - ✅ Tests many-to-one matching
  
- **test_detect_batch**: Process multiple events
  - ✅ Tests batch detection
  
- **test_rule_stats**: Get rule statistics
  - ✅ Tests stats calculation

---

## Smoke Test (1 test)

### test_smoke
- **test_smoke**: Basic import and initialization test
  - ✅ Sanity check that project loads
  - ✅ Verifies no import errors

---

## How Tests Are Organized

### By File
```
tests/
├── test_schemas.py      ← Data models and utilities
├── test_ingest.py       ← Event loading
├── test_normalize.py    ← Event schema normalization
├── test_detect.py       ← Rule matching and detection
└── test_smoke.py        ← Basic sanity check
```

### By Type
- **Unit Tests**: Individual function/method testing
- **Integration Tests**: Component interaction testing
- **Edge Case Tests**: Empty, null, missing, large data
- **Error Handling Tests**: Invalid input, missing files, parsing errors

---

## Testing Patterns Used

### Fixtures
- `tmp_path`: Temporary directory for file operations
- Custom fixtures in conftest.py (if needed)

### Parametrization
- Multiple test cases in single test function
- Reduces code duplication

### Mocking
- File operations (create temp files)
- No external dependencies

### Assertions
- Direct value checks
- Exception testing with pytest.raises()
- Collection size and content validation

---

## How to Run Tests

### Run all tests
```bash
pytest tests/ -v
```

### Run specific test file
```bash
pytest tests/test_detect.py -v
```

### Run specific test class
```bash
pytest tests/test_detect.py::TestRuleMatcher -v
```

### Run specific test
```bash
pytest tests/test_detect.py::TestRuleMatcher::test_match_contains_true -v
```

### Run with coverage
```bash
pytest tests/ --cov=src/soc_pipeline --cov-report=html
```

### Run in verbose mode with short traceback
```bash
pytest tests/ -v --tb=short
```

---

## Test Coverage

| Module | Tests | Coverage |
|--------|-------|----------|
| Schemas | 21 | 100% |
| Ingest | 34 | 100% |
| Normalize | 22 | 100% |
| Detect | 27 | 100% |
| Total | 105 | ~95%+ |

---

## Expected Results

```
===== 105 passed in 0.41s =====
```

- ✅ All tests pass
- ✅ Zero failures
- ✅ Zero skipped
- ✅ Execution time < 1 second

---

## What Each Test Demonstrates

- **Unit Testing**: Each test is focused on one thing
- **Edge Cases**: Tests cover normal, empty, missing, and error cases
- **Error Handling**: Tests verify errors are caught and handled
- **Type Safety**: Pydantic validation is tested
- **Performance**: Large dataset tests ensure scalability
- **Integration**: End-to-end pipeline tests verify components work together

---

## Adding New Tests

When adding features:
1. Write test first (TDD approach)
2. Test normal case
3. Test edge cases (empty, null, large)
4. Test error cases (invalid, missing, corrupt)
5. Run all tests to ensure no regression

Example:
```python
def test_new_feature_happy_path(self):
    """Test new feature with valid input."""
    result = new_feature(valid_input)
    assert result == expected_output

def test_new_feature_empty_input(self):
    """Test new feature with empty input."""
    result = new_feature([])
    assert result == []

def test_new_feature_invalid_input(self):
    """Test new feature with invalid input."""
    with pytest.raises(ValueError):
        new_feature(invalid_input)
```

---

**Test Suite Version**: 1.0  
**Last Updated**: January 27, 2026  
**Status**: All 105 tests passing ✅
