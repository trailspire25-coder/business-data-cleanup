# Customer Data Cleaning & Validation — Case Study

## Project Overview

This case study demonstrates the use of a Python-based data cleaning and validation tool to identify, standardize, and separate problematic customer records from a sample business dataset.

The application is designed to help businesses improve the quality and consistency of their CSV customer data before using it for reporting, CRM imports, customer communication, or other operational processes.

## The Problem

Customer datasets can contain incomplete information, duplicate entries, inconsistent formatting, and invalid contact details.

These problems can affect reporting accuracy, customer communication, and the reliability of business records.

## The Solution

I developed a Python application that processes CSV files and performs:

- Column heading recognition and mapping.
- Missing-data inspection.
- Email validation and standardization.
- International phone number validation and normalization.
- Text cleanup and capitalization standardization.
- Duplicate customer detection.
- Record validation and classification.
- CSV export and data-quality reporting.

## Demonstration Results

A sample customer dataset containing 12 records was processed.

| Processing result | Records |
|---|---:|
| Total records processed | 12 |
| Clean records | 6 |
| Duplicate records | 2 |
| Rejected records | 4 |

### Issues identified

- Missing customer names.
- Missing phone numbers.
- Missing city information.
- Invalid international phone numbers.
- Duplicate customer email addresses.
- Inconsistent city capitalization.

### Output files

The application generated four separate outputs:

- `cleaned_records.csv` — records that passed validation.
- `duplicate_records.csv` — duplicate entries identified.
- `rejected_records.csv` — records requiring correction or review.
- `data_quality_report.txt` — processing summary and data-quality findings.

## Technical Implementation

**Technologies:** Python, CSV, pathlib, regular expressions, phonenumbers, pytest.

The application uses modular processing and validation functions, configurable dataset mappings, and automated tests.

## Testing

The project includes 40 automated tests covering:

- Email validation.
- International phone numbers.
- Date handling.
- Numeric normalization.
- Duplicate detection.
- CSV loading.
- Record validation.
- Text normalization.
- Report generation.

All 40 tests passed in the latest test run.

## Project Repository

[Business Data Cleanup — GitHub](https://github.com/trailspire25-coder/business-data-cleanup)

## Intended Business Use

This tool demonstrates a practical approach to cleaning and validating structured business data. It can serve as a starting point for customer-data cleanup, spreadsheet preparation, CSV validation, and data-quality support services.

*Note: The demonstration uses a small sample dataset. Results describe this specific test run and should not be interpreted as a benchmark of performance on larger business datasets.*