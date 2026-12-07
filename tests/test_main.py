
import csv
from pathlib import Path

import pytest
import main as app


# --------------------------------------------------
# TEST DATA HELPERS
# --------------------------------------------------

def valid_customer(**overrides):
    record = {
        "customer_id": "101",
        "name": "John Smith",
        "email": "john@example.com",
        "phone": "+14155552671",
        "city": "New York"
    }
    record.update(overrides)
    return record


# --------------------------------------------------
# 1. HEADER NORMALIZATION
# --------------------------------------------------

def test_normalize_header():
    assert app.normalize_header("Customer Name") == "customer_name"


def test_map_alternative_column_headings():
    headers = [
        "Customer ID",
        "Customer Name",
        "Email Address",
        "Mobile Number",
        "Location"
    ]

    mapped = app.map_columns(headers)

    assert mapped == [
        "customer_id",
        "name",
        "email",
        "phone",
        "city"
    ]


def test_duplicate_mapped_headings_are_rejected():
    headers = ["email", "Email Address"]

    with pytest.raises(ValueError):
        app.map_columns(headers)


# --------------------------------------------------
# 2. EMAIL VALIDATION
# --------------------------------------------------

@pytest.mark.parametrize(
    "email",
    [
        "john@example.com",
        "jane.doe@company.co.uk",
        "user+sales@example.org"
    ]
)
def test_valid_emails(email):
    assert app.valid_email(email) is True


@pytest.mark.parametrize(
    "email",
    [
        "invalid-email",
        "john@",
        "@example.com",
        "john..smith@example.com",
        "john@example",
    ]
)
def test_invalid_emails(email):
    assert app.valid_email(email) is False


# --------------------------------------------------
# 3. INTERNATIONAL PHONE VALIDATION
# --------------------------------------------------

@pytest.mark.parametrize(
    "phone",
    [
        "+14155552671",
        "+442079460018",
        "+233241234567"
    ]
)
def test_valid_international_phone_numbers(phone):
    assert app.validate_phone(phone) is True


def test_ghana_national_phone_number():
    assert app.validate_phone("0241234567") is True


def test_invalid_phone_number():
    assert app.validate_phone("12345") is False


def test_phone_normalization():
    result = app.normalize_phone("+14155552671")

    assert result == "+14155552671"


# --------------------------------------------------
# 4. DATE VALIDATION
# --------------------------------------------------

def test_iso_date():
    result = app.parse_date("2024-12-31")

    assert result.strftime("%Y-%m-%d") == "2024-12-31"


def test_day_first_date():
    result = app.parse_date("31/12/2024")

    assert result.strftime("%Y-%m-%d") == "2024-12-31"


def test_ambiguous_date_is_rejected():
    with pytest.raises(ValueError, match="Ambiguous date"):
        app.parse_date("05/06/2024")


def test_invalid_date_is_rejected():
    with pytest.raises(ValueError):
        app.parse_date("2024-15-40")


# --------------------------------------------------
# 5. NUMERIC NORMALIZATION
# --------------------------------------------------

def test_numeric_normalization():
    assert app.normalize_numeric("$1,234.50") == "1234.50"


def test_currency_code_normalization():
    assert app.normalize_numeric("USD 1,250.75") == "1250.75"


# --------------------------------------------------
# 6. PRODUCT VALIDATION
# --------------------------------------------------

def test_valid_product():
    record = {
        "quantity": "10",
        "unit_price": "25.50"
    }

    assert app.validate_products(record) == []


def test_negative_quantity():
    record = {
        "quantity": "-5",
        "unit_price": "25.50"
    }

    assert "Quantity cannot be negative" in (
        app.validate_products(record)
    )


def test_negative_unit_price():
    record = {
        "quantity": "5",
        "unit_price": "-10"
    }

    assert "Unit price cannot be negative" in (
        app.validate_products(record)
    )


def test_fractional_quantity_is_rejected():
    record = {
        "quantity": "2.5",
        "unit_price": "10"
    }

    assert "Quantity must be a whole number" in (
        app.validate_products(record)
    )


# --------------------------------------------------
# 7. CUSTOMER RECORD VALIDATION
# --------------------------------------------------

def test_valid_customer_record():
    record = valid_customer()

    errors = app.validate_record(
        record,
        "customers",
        app.DATASET_TEMPLATES["customers"]
    )

    assert errors == []


def test_missing_customer_name():
    record = valid_customer(name="")

    errors = app.validate_record(
        record,
        "customers",
        app.DATASET_TEMPLATES["customers"]
    )

    assert "Missing name" in errors


def test_invalid_customer_email():
    record = valid_customer(email="not-an-email")

    errors = app.validate_record(
        record,
        "customers",
        app.DATASET_TEMPLATES["customers"]
    )

    assert "Invalid email format" in errors


# --------------------------------------------------
# 8. DUPLICATE DETECTION
# --------------------------------------------------

def test_duplicate_customers_are_detected():
    records = [
        valid_customer(),
        valid_customer(
            customer_id="102",
            name="Another Customer",
            email="JOHN@EXAMPLE.COM"
        )
    ]

    normalized = app.normalize_data(
        records,
        app.DATASET_TEMPLATES["customers"]
    )

    cleaned, duplicates, rejected = app.process_records(
        normalized,
        "customers",
        app.DATASET_TEMPLATES["customers"]
    )

    assert len(cleaned) == 1
    assert len(duplicates) == 1
    assert len(rejected) == 0


# --------------------------------------------------
# 9. CSV LOADING
# --------------------------------------------------

def test_load_csv_with_alternative_headings(tmp_path):
    csv_file = tmp_path / "alternative_customers.csv"

    csv_file.write_text(
        "Customer ID,Customer Name,Email Address,"
        "Mobile Number,Location\n"
        "201,Michael Adams,MICHAEL@EXAMPLE.COM,"
        "0241234567,accra\n",
        encoding="utf-8"
    )

    records, dataset_type, configuration, skipped = (
        app.load_csv(csv_file)
    )

    assert dataset_type == "customers"
    assert len(records) == 1
    assert records[0]["name"] == "Michael Adams"
    assert records[0]["email"] == "MICHAEL@EXAMPLE.COM"
    assert skipped == 0


def test_blank_csv_rows_are_skipped(tmp_path):
    csv_file = tmp_path / "customers.csv"

    csv_file.write_text(
        "customer_id,name,email,phone,city\n"
        "101,John Smith,john@example.com,"
        "+14155552671,New York\n"
        ",,,,\n",
        encoding="utf-8"
    )

    records, dataset_type, configuration, skipped = (
        app.load_csv(csv_file)
    )

    assert len(records) == 1
    assert skipped == 1


def test_missing_csv_file():
    with pytest.raises(FileNotFoundError):
        app.load_csv("file_that_does_not_exist.csv")


def test_non_csv_file_is_rejected(tmp_path):
    file_path = tmp_path / "customers.txt"
    file_path.write_text("test", encoding="utf-8")

    with pytest.raises(ValueError, match="CSV extension"):
        app.load_csv(file_path)


# --------------------------------------------------
# 10. MISSING DATA INSPECTION
# --------------------------------------------------

def test_missing_data_inspection():
    records = [
        valid_customer(),
        valid_customer(name="", city="")
    ]

    result = app.inspect_data(records)

    assert result["name"] == 1
    assert result["city"] == 1
    assert result["email"] == 0


def test_empty_records_return_empty_inspection():
    assert app.inspect_data([]) == {}


# --------------------------------------------------
# 11. REPORT GENERATION
# --------------------------------------------------

def test_report_generation():
    cleaned = [valid_customer()]

    report = app.generate_report(
        total=1,
        cleaned=cleaned,
        duplicates=[],
        rejected=[],
        missing_data={
            "name": 0,
            "email": 0
        },
        skipped_rows=0
    )

    assert "BUSINESS DATA QUALITY REPORT" in report
    assert "Clean records: 1" in report
    assert "Rejected records: 0" in report


def test_report_rejects_zero_records():
    with pytest.raises(ValueError):
        app.generate_report(
            0, [], [], [], {}, 0
        )



def test_normalize_data_standardizes_name_and_city():
    records = [
        {
            "name": "  JOHN   MENSAH ",
            "city": " accra "
        }
    ]

    configuration = {
        "text_fields": {"name", "city"}
    }

    result = app.normalize_data(records, configuration)

    assert result[0]["name"] == "John Mensah"
    assert result[0]["city"] == "Accra"
