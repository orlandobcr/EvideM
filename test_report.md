# Test Execution Report - EvideM Project

**Date**: Saturday, November 1, 2025  
**Executed by**: System Test Runner

## Executive Summary

This report summarizes the test execution results for the EvideM project, which includes:
1. Main project tests in `src/` directory
2. Regex-based extraction project tests for VIH and CANCER

## Test Results Summary

### 1. Main Project Tests (`/tests/unit/`)

**Total Tests**: 22  
**Passed**: 17 ✅  
**Failed**: 5 ❌  
**Success Rate**: 77.3%

#### Passed Tests ✅
- `test_preprocessor.py` (6/10 passed):
  - test_initialization
  - test_empty_text
  - test_encoding_fixes
  - test_unicode_normalization
  - test_whitespace_normalization
  - test_clean_text_method
  - test_split_sentences

- `test_regex_engine.py` (11/12 passed):
  - test_initialization
  - test_extract_medication_drug_name
  - test_extract_medication_dose
  - test_extract_with_context
  - test_exclusion_patterns
  - test_extract_laboratory_values
  - test_pattern_config_creation
  - test_empty_text_extraction
  - test_case_insensitive_matching
  - test_multiple_matches_in_text

#### Failed Tests ❌
- `test_preprocessor.py`:
  - test_section_detection - Section detection not finding expected sections
  - test_section_content_extraction - Diagnostic section not found
  - test_ocr_artifact_cleaning - Page numbers not being removed
  - test_custom_config - Sections not being created with custom config

- `test_regex_engine.py`:
  - test_extract_medications_grouped - Only finding 1 medication instead of 2

### 2. Regex-Based Extraction Project Tests

**Total Tests**: 44  
**Passed**: 5 ✅  
**Failed**: 39 ❌  
**Success Rate**: 11.4%

#### Test Categories:

##### VIH Tests (22 tests)
- **Unit Tests** (11 tests):
  - Passed: 3 (initialization, invalid data exception, specific variables)
  - Failed: 8 (mostly due to AttributeError: 'list' object has no attribute 'isin')

- **Integration Tests** (11 tests):
  - Passed: 1 (error handling)
  - Failed: 10 (FileNotFoundError for Logs/bot.txt and AttributeError issues)

##### CANCER Tests (22 tests)
- **Unit Tests** (11 tests):
  - Passed: 1 (initialization)
  - Failed: 10 (AttributeError and import errors)

- **Integration Tests** (11 tests):
  - Passed: 1 (error handling)
  - Failed: 10 (FileNotFoundError and AttributeError issues)

## Key Issues Identified

### 1. Main Project Issues
- **Encoding Fix**: Successfully fixed the unicode character encoding issue in `preprocessor.py`
- **Section Detection**: The section detection logic needs review - it's not properly identifying clinical sections
- **Medication Grouping**: The regex engine is not grouping medications correctly when multiple are present

### 2. Regex Project Issues
- **Missing Directory**: `Logs/` directory doesn't exist, causing FileNotFoundError
- **AttributeError**: Code is treating pandas operations on list objects (`.isin()` method)
- **Import Errors**: Missing `calificacion_variable` function in audit module
- **Syntax Warnings**: Multiple regex patterns with invalid escape sequences

## Recommendations

### Immediate Actions
1. Create the missing `Logs/` directory in the regex project
2. Fix the AttributeError by ensuring proper pandas DataFrame usage
3. Add the missing `calificacion_variable` function to the audit module
4. Fix regex patterns with proper escape sequences

### Code Quality Improvements
1. Update section detection patterns in the preprocessor
2. Improve medication grouping logic in the regex engine
3. Add proper error handling for missing directories
4. Update test fixtures to match current code expectations

### Testing Strategy
1. Set up proper test environment with all required directories
2. Mock file system operations in tests to avoid dependency on physical directories
3. Add integration tests for the main project
4. Improve test coverage for edge cases

## Test Execution Commands Used

```bash
# Main project tests
cd /Users/orlandoandresfajardo/EvideM
python -m pytest tests/unit/ -v

# Regex project tests
cd /Users/orlandoandresfajardo/EvideM/regex_based_related_extraction_project/tests
python run_tests.py
```

## Environment Details
- Python Version: 3.12.4
- pytest Version: 8.3.5
- Operating System: Darwin 24.6.0
- All required dependencies were installed

## Conclusion

While the main project has a reasonable test success rate (77.3%), the regex-based extraction project requires significant attention with only 11.4% of tests passing. The primary issues are:
1. Missing directories and files
2. Code expecting pandas DataFrames but receiving lists
3. Missing functions in imported modules

These issues should be addressed before the code can be considered production-ready.
