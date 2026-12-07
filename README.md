# Business Data Cleanup & Validation Tool

A Python-based data cleaning and validation application designed to help businesses improve the quality, consistency, and reliability of their CSV datasets.

The application processes business records, identifies data quality issues, detects duplicates, standardizes values, and exports cleaned, duplicate, and rejected records for further review.

## Features

- **Multiple Dataset Support:** Processes customer, employee, product, and supplier datasets.
- **Flexible Column Mapping:** Recognizes alternative column headings from different CSV sources.
- **Data Cleaning:** Standardizes text, email addresses, phone numbers, dates, and numeric values.
- **International Phone Validation:** Supports international phone formats and configurable national number regions.
- **Email Validation:** Identifies incorrectly formatted email addresses.
- **Date Validation:** Supports standard date formats and identifies ambiguous or invalid dates.
- **Numeric Validation:** Handles numeric values with configurable decimal and thousands separators.
- **Duplicate Detection:** Identifies duplicate business records using configured dataset-specific fields.
- **Missing Data Inspection:** Reports missing values across dataset columns.
- **Record Classification:** Separates valid, duplicate, and rejected records.
- **Automated Reporting:** Generates data quality reports for each processed dataset.
- **CSV Export:** Saves processed results in separate output folders.

## Supported Datasets

| Dataset | Example Fields |
|---|---|
| Customers | Customer ID, Name, Email, Phone, City |
| Employees | Employee ID, Name, Email, Phone, Department |
| Products | Product ID, Product Name, Category, Quantity, Unit Price |
| Suppliers | Supplier ID, Supplier Name, Email, Phone, City |

The application also supports recognized alternative column headings, making it more flexible when working with CSV files from different business systems.

## Technologies

- Python
- CSV
- pathlib
- phonenumbers
- pytest

## Project Structure

```text
business-data-cleanup/
│
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── customers.csv
├── employees.csv
├── products.csv
├── suppliers.csv
│
├── tests/
│   ├── test_main.py
│   └── test_data/
│       └── alternative_customers.csv
│
└── output/
    ├── customers/
    ├── employees/
    ├── products/
    └── suppliers/
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/trailspire25-coder/business-data-cleanup.git
```

### 2. Navigate into the project folder

```bash
cd business-data-cleanup
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

## Usage

Run the application:

```bash
python main.py
```

Enter the CSV filename when prompted.

For example:

```text
Enter CSV filename (press Enter for customers.csv):
customers.csv
```

The application will inspect, clean, validate, and classify the records.

## Output Files

Processed files are saved in the `output/` directory, organized by dataset.

Each processed dataset produces:

| File | Description |
|---|---|
| cleaned_records.csv | Records that passed validation |
| duplicate_records.csv | Records identified as duplicates |
| rejected_records.csv | Records that failed validation |
| data_quality_report.txt | Summary of data quality findings |

## Testing

The project includes automated tests using pytest.

Run the test suite:

```bash
python -m pytest -v
```

The current test suite contains 39 passing tests covering data normalization, validation, duplicate detection, CSV loading, and report generation.

## Configuration

The application includes configurable settings for:

- Default phone region
- Date interpretation
- Decimal separator
- Thousands separator

These settings allow the application to accommodate different regional data formats.

## Intended Use

This tool is intended for business data preparation, CSV data quality checks, record validation, and data cleaning workflows.

It can serve as a starting point for businesses that need to prepare inconsistent datasets before importing them into databases, reporting systems, or other business applications.

## Limitations

- Processes CSV files rather than Excel workbooks directly.
- Uses one configured numeric separator convention per file.
- Does not perform currency exchange or conversion.
- Date formats that cannot be interpreted reliably may be rejected for manual review.
- Validation rules are based on the supported dataset structures and may require configuration for specialized business data.
