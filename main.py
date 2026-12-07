
import csv
import re
from pathlib import Path
from collections import Counter
from decimal import Decimal, InvalidOperation
from datetime import datetime

import phonenumbers
from phonenumbers import NumberParseException


# ==================================================
# 1. GLOBAL CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

# Set to "DMY" or "MDY" if your source data uses that
# date convention. Leave as None to reject ambiguous dates.
DATE_ORDER = None

# Default is international phone numbers with country code.
# Set a default region such as "GH", "US", or "GB" only
# when your input files contain national-format numbers.
DEFAULT_PHONE_REGION = "GH"

# Numeric convention:
# 1,234.56 -> DECIMAL_SEPARATOR=".", THOUSANDS_SEPARATOR=","
# 1.234,56 -> DECIMAL_SEPARATOR=",", THOUSANDS_SEPARATOR="."
DECIMAL_SEPARATOR = "."
THOUSANDS_SEPARATOR = ","

DATE_FIELDS = {
    "date_of_birth",
    "hire_date",
    "order_date",
    "expiry_date"
}

# Common currency codes. Currency is not converted.
CURRENCY_CODES = {
    "USD", "EUR", "GBP", "GHS", "NGN", "KES", "ZAR",
    "CAD", "AUD", "NZD", "JPY", "CNY", "INR", "CHF",
    "AED", "SAR", "SGD", "HKD", "BRL", "MXN", "XOF",
    "XAF", "UGX", "TZS", "RWF", "EGP", "MAD"
}


# ==================================================
# 2. COLUMN ALIASES
# ==================================================

COLUMN_ALIASES = {
    "customer_id": [
        "customer_id", "customerid", "client_id", "clientid"
    ],
    "employee_id": [
        "employee_id", "employeeid", "staff_id", "staffid"
    ],
    "supplier_id": [
        "supplier_id", "supplierid", "vendor_id", "vendorid"
    ],
    "product_id": [
        "product_id", "productid", "sku", "item_id"
    ],
    "name": [
        "name", "customer_name", "client_name",
        "full_name", "employee_name"
    ],
    "supplier_name": [
        "supplier_name", "vendor_name"
    ],
    "product_name": [
        "product_name", "item_name"
    ],
    "email": [
        "email", "email_address", "e_mail"
    ],
    "phone": [
        "phone", "phone_number", "mobile",
        "mobile_number", "telephone", "contact_number"
    ],
    "city": ["city", "town", "location"],
    "department": ["department", "division", "unit"],
    "category": [
        "category", "product_category", "item_category"
    ],
    "quantity": ["quantity", "qty", "stock_quantity", "stock"],
    "unit_price": [
        "unit_price", "price", "selling_price", "cost_per_unit"
    ],
    "date_of_birth": ["date_of_birth", "dob", "birth_date"],
    "hire_date": ["hire_date", "date_hired", "employment_date"],
    "order_date": ["order_date", "date_ordered"],
    "expiry_date": ["expiry_date", "expiration_date"]
}


# ==================================================
# 3. DATASET CONFIGURATION
# ==================================================

DATASET_TEMPLATES = {
    "customers": {
        "columns": {
            "customer_id", "name", "email", "phone", "city"
        },
        "duplicate_key": "email",
        "text_fields": ["name", "city"]
    },

    "employees": {
        "columns": {
            "employee_id", "name", "email",
            "phone", "department"
        },
        "duplicate_key": "email",
        "text_fields": ["name", "department"]
    },

    "products": {
        "columns": {
            "product_id", "product_name", "category",
            "quantity", "unit_price"
        },
        "duplicate_key": "product_id",
        "text_fields": ["product_name", "category"]
    },

    "suppliers": {
        "columns": {
            "supplier_id", "supplier_name",
            "email", "phone", "city"
        },
        "duplicate_key": "email",
        "text_fields": ["supplier_name", "city"]
    }
}


# ==================================================
# 4. NORMALIZE COLUMN HEADINGS
# ==================================================

def normalize_header(header):
    header = header.strip().lower()
    header = re.sub(r"[^a-z0-9]+", "_", header)
    return header.strip("_")


def map_columns(fieldnames):
    alias_lookup = {}

    for standard_name, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            alias_lookup[normalize_header(alias)] = standard_name

    mapped_headers = []

    for header in fieldnames:
        if not header or not header.strip():
            raise ValueError("CSV contains an empty column heading.")

        normalized = normalize_header(header)
        mapped_headers.append(
            alias_lookup.get(normalized, normalized)
        )

    if len(mapped_headers) != len(set(mapped_headers)):
        raise ValueError(
            "Two or more columns map to the same field. "
            "Please correct the column headings."
        )

    return mapped_headers


# ==================================================
# 5. IDENTIFY DATASET AND LOAD CSV
# ==================================================

def load_csv(filename):
    file_path = Path(filename).expanduser()

    if not file_path.is_absolute():
        file_path = (Path.cwd() / file_path).resolve()

    if not file_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    if not file_path.is_file():
        raise ValueError("Input path is not a file.")

    if file_path.suffix.lower() != ".csv":
        raise ValueError("Input file must have a CSV extension.")

    # Prevent processing generated output as a new input file.
    try:
        file_path.relative_to(OUTPUT_DIR.resolve())
        raise ValueError(
            "Please select an original input CSV, not a file "
            "inside the output folder."
        )
    except ValueError as error:
        if str(error).startswith("Please select"):
            raise

    records = []
    skipped_rows = 0

    with file_path.open(
        "r", newline="", encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(
            file,
            strict=True,
            restkey="__extra_values__"
        )

        if not reader.fieldnames:
            raise ValueError("CSV file has no column headings.")

        original_headers = reader.fieldnames
        mapped_headers = map_columns(original_headers)
        headers = set(mapped_headers)

        dataset_type = None
        configuration = None

        for name, template in DATASET_TEMPLATES.items():
            if template["columns"].issubset(headers):
                dataset_type = name
                configuration = template
                break

        if not configuration:
            raise ValueError(
                "Dataset type not recognized. Required columns "
                "are missing or unsupported."
            )

        for row in reader:
            normalized_record = {}

            for original, standard in zip(
                original_headers, mapped_headers
            ):
                normalized_record[standard] = row.get(original)

            extra_values = row.get("__extra_values__")

            # Completely blank rows are skipped.
            if (
                all(
                    not str(value or "").strip()
                    for value in normalized_record.values()
                )
                and not extra_values
            ):
                skipped_rows += 1
                continue

            if extra_values:
                normalized_record["__row_error"] = (
                    "Row contains more values than the column headings"
                )

            records.append(normalized_record)

    return (
        records,
        dataset_type,
        configuration,
        skipped_rows
    )


# ==================================================
# 6. INSPECT MISSING DATA
# ==================================================

def inspect_data(records):
    if not records:
        return {}

    fields = [
        field for field in records[0]
        if not field.startswith("__")
    ]

    missing_data = {}

    for field in fields:
        missing_data[field] = sum(
            1 for record in records
            if not str(record.get(field) or "").strip()
        )

    return missing_data


# ==================================================
# 7. NORMALIZE INTERNATIONAL PHONE NUMBERS
# ==================================================

def normalize_phone(phone):
    phone = str(phone).strip()

    try:
        parsed = phonenumbers.parse(
            phone,
            DEFAULT_PHONE_REGION
        )

        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(
                parsed,
                phonenumbers.PhoneNumberFormat.E164
            )

    except NumberParseException:
        pass

    # Keep the original value so validation can reject it
    # with a useful reason.
    return phone


def validate_phone(phone):
    try:
        parsed = phonenumbers.parse(
            phone,
            DEFAULT_PHONE_REGION
        )

        return phonenumbers.is_valid_number(parsed)

    except NumberParseException:
        return False


# ==================================================
# 8. NORMALIZE AND VALIDATE DATES
# ==================================================

def parse_date(value):
    value = str(value).strip()

    if not value:
        return None

    # ISO date is unambiguous.
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        pass

    # Year-first formats.
    for date_format in ("%Y/%m/%d", "%Y.%m.%d"):
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            pass

    # Try common slash and dash formats.
    for separator in ("/", "-", "."):
        parts = value.split(separator)

        if len(parts) != 3:
            continue

        first, second, third = parts

        if not all(part.isdigit() for part in parts):
            continue

        if len(third) != 4:
            continue

        first_num = int(first)
        second_num = int(second)

        if first_num <= 12 and second_num <= 12:
            if first_num != second_num and DATE_ORDER is None:
                raise ValueError("Ambiguous date format")

            if DATE_ORDER == "MDY":
                date_format = f"%m{separator}%d{separator}%Y"
            else:
                date_format = f"%d{separator}%m{separator}%Y"

        elif first_num > 12:
            date_format = f"%d{separator}%m{separator}%Y"

        else:
            date_format = f"%m{separator}%d{separator}%Y"

        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue

    raise ValueError("Unrecognized or invalid date format")


def normalize_date(value):
    try:
        return parse_date(value).strftime("%Y-%m-%d")
    except (ValueError, AttributeError):
        return value


# ==================================================
# 9. NORMALIZE INTERNATIONAL NUMERIC VALUES
# ==================================================

def normalize_numeric(value):
    value = str(value).strip()

    if not value:
        return value

    # Remove common currency codes at the beginning or end.
    currency_pattern = (
        r"(?i)\b(" + "|".join(CURRENCY_CODES) + r")\b"
    )
    value = re.sub(currency_pattern, "", value).strip()

    # Remove currency symbols and spaces, retaining digits,
    # minus signs, and configured decimal/thousands separators.
    allowed = (
        "0-9\\-"
        + re.escape(DECIMAL_SEPARATOR)
        + re.escape(THOUSANDS_SEPARATOR)
    )

    value = re.sub(f"[^{allowed}]", "", value)

    if THOUSANDS_SEPARATOR:
        value = value.replace(THOUSANDS_SEPARATOR, "")

    if DECIMAL_SEPARATOR != ".":
        value = value.replace(DECIMAL_SEPARATOR, ".")

    return value


# ==================================================
# 10. NORMALIZE DATA
# ==================================================


def normalize_data(records, configuration):
    normalized_records = []
    text_fields = configuration["text_fields"]

    for record in records:
        cleaned_record = {}

        for field, raw_value in record.items():
            if field.startswith("__"):
                cleaned_record[field] = raw_value
                continue

            value = str(raw_value or "").strip()

            if field == "email":
                value = value.lower()

            elif field == "phone" and value:
                value = normalize_phone(value)

            elif field in text_fields:
                value = re.sub(r"\s+", " ", value)

                if field in {"name", "city"}:
                    value = value.title()

            elif field in DATE_FIELDS and value:
                value = normalize_date(value)

            elif field in {"unit_price", "quantity"} and value:
                value = normalize_numeric(value)

            cleaned_record[field] = value

        normalized_records.append(cleaned_record)

    return normalized_records


# ==================================================
# 11. VALIDATE EMAILS
# ==================================================

def valid_email(email):
    if len(email) > 254:
        return False

    pattern = (
        r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+"
        r"@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
        r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$"
    )

    if not re.fullmatch(pattern, email):
        return False

    if ".." in email:
        return False

    return True


# ==================================================
# 12. VALIDATE DATES
# ==================================================

def validate_dates(record):
    errors = []

    for field in DATE_FIELDS:
        value = record.get(field, "")

        if value:
            try:
                parse_date(value)
            except ValueError as error:
                errors.append(f"{field}: {error}")

    return errors


# ==================================================
# 13. VALIDATE NUMERIC VALUES
# ==================================================

def validate_products(record):
    errors = []

    quantity = record.get("quantity", "")
    unit_price = record.get("unit_price", "")

    if quantity:
        try:
            quantity_value = Decimal(quantity)

            if not quantity_value.is_finite():
                errors.append("Quantity must be finite")

            elif quantity_value < 0:
                errors.append("Quantity cannot be negative")

            elif quantity_value != quantity_value.to_integral_value():
                errors.append("Quantity must be a whole number")

        except InvalidOperation:
            errors.append("Quantity must be numeric")

    if unit_price:
        try:
            price_value = Decimal(unit_price)

            if not price_value.is_finite():
                errors.append("Unit price must be finite")

            elif price_value < 0:
                errors.append("Unit price cannot be negative")

        except InvalidOperation:
            errors.append("Unit price must be numeric")

    return errors


# ==================================================
# 14. VALIDATE RECORDS
# ==================================================

def validate_record(record, dataset_type, configuration):
    errors = []

    if record.get("__row_error"):
        errors.append(record["__row_error"])

    for field in configuration["columns"]:
        value = record.get(field)

        if not isinstance(value, str) or not value.strip():
            errors.append(f"Missing {field}")

    email = record.get("email", "")

    if email and not valid_email(email):
        errors.append("Invalid email format")

    phone = record.get("phone", "")

    if phone and not validate_phone(phone):
        errors.append("Invalid international phone number")

    errors.extend(validate_dates(record))

    if "quantity" in record or "unit_price" in record:
        errors.extend(validate_products(record))

    return errors


# ==================================================
# 15. PROCESS AND CLASSIFY RECORDS
# ==================================================

def process_records(records, dataset_type, configuration):
    cleaned = []
    duplicates = []
    rejected = []

    seen_values = set()
    duplicate_key = configuration["duplicate_key"]

    for record in records:
        errors = validate_record(
            record, dataset_type, configuration
        )

        output_record = {
            key: value for key, value in record.items()
            if not key.startswith("__")
        }

        if errors:
            rejected_record = output_record.copy()
            rejected_record["rejection_reasons"] = "; ".join(errors)
            rejected.append(rejected_record)
            continue

        duplicate_value = (
            record[duplicate_key].strip().casefold()
        )

        if duplicate_value in seen_values:
            duplicates.append(output_record)
            continue

        seen_values.add(duplicate_value)
        cleaned.append(output_record)

    return cleaned, duplicates, rejected


# ==================================================
# 16. EXPORT CSV FILES
# ==================================================

def export_csv(filename, records, fieldnames):
    with open(
        filename, "w", newline="", encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="raise"
        )

        writer.writeheader()
        writer.writerows(records)


# ==================================================
# 17. GENERATE BUSINESS QUALITY REPORT
# ==================================================

def generate_report(
    total,
    cleaned,
    duplicates,
    rejected,
    missing_data,
    skipped_rows
):
    if total == 0:
        raise ValueError(
            "Cannot generate a report with zero records."
        )

    clean_percentage = len(cleaned) / total * 100
    duplicate_percentage = len(duplicates) / total * 100
    rejected_percentage = len(rejected) / total * 100

    error_counts = Counter()

    for record in rejected:
        reasons = record.get("rejection_reasons", "")

        for reason in reasons.split("; "):
            if reason:
                error_counts[reason] += 1

    report = [
        "=" * 55,
        "BUSINESS DATA QUALITY REPORT",
        "=" * 55,
        "\n1. PROCESSING SUMMARY",
        "-" * 40,
        f"Records processed: {total}",
        f"Blank rows skipped: {skipped_rows}",
        f"Clean records: {len(cleaned)}",
        f"Duplicate records: {len(duplicates)}",
        f"Rejected records: {len(rejected)}",
        "\n2. RECORD PERCENTAGES",
        "-" * 40,
        f"Clean: {clean_percentage:.2f}%",
        f"Duplicates: {duplicate_percentage:.2f}%",
        f"Rejected: {rejected_percentage:.2f}%",
        "\n3. DATA QUALITY SCORE",
        "-" * 40,
        f"Valid unique records: {clean_percentage:.2f}%",
        "Score = clean unique records divided by all nonblank records.",
        "\n4. MISSING DATA",
        "-" * 40
    ]

    for field, count in missing_data.items():
        percentage = count / total * 100
        report.append(
            f"{field}: {count} missing ({percentage:.2f}%)"
        )

    report.extend([
        "\n5. REJECTION REASONS",
        "-" * 40
    ])

    if error_counts:
        for reason, count in error_counts.most_common():
            percentage = count / total * 100
            report.append(
                f"{reason}: {count} occurrences "
                f"({percentage:.2f}%)"
            )
    else:
        report.append("No rejected records.")

    report.extend([
        "\n6. BUSINESS INSIGHTS",
        "-" * 40
    ])

    if error_counts:
        issue, count = error_counts.most_common(1)[0]
        report.append(f"Most frequent issue: {issue}")
        report.append(f"Occurrences: {count}")
        report.append(
            "Recommendation: Review and correct affected records."
        )
    else:
        report.append("No validation issues found.")

    if duplicates:
        report.append(
            f"Review {len(duplicates)} duplicate records."
        )

    if clean_percentage < 70:
        report.append("Overall data quality needs improvement.")
    elif clean_percentage < 90:
        report.append("Overall data quality is moderate.")
    else:
        report.append("Overall data quality is strong.")

    report.extend([
        "\n" + "=" * 55,
        "END OF REPORT",
        "=" * 55
    ])

    return "\n".join(report)


# ==================================================
# 18. MAIN APPLICATION
# ==================================================

def main():
    input_file = input(
        "Enter CSV filename (press Enter for customers.csv): "
    ).strip()

    if not input_file:
        input_file = "customers.csv"

    try:
        (
            records,
            dataset_type,
            configuration,
            skipped_rows
        ) = load_csv(input_file)

        if not records:
            print("No usable records found in the CSV file.")
            return

        print(f"\nDataset identified: {dataset_type.title()}")
        print(f"Records loaded: {len(records)}")
        print(f"Blank rows skipped: {skipped_rows}")

        missing_data = inspect_data(records)

        print("\nDATA QUALITY INSPECTION")

        for field, count in missing_data.items():
            print(f"{field}: {count} missing")

        records = normalize_data(records, configuration)

        cleaned, duplicates, rejected = process_records(
            records, dataset_type, configuration
        )

        output_dir = OUTPUT_DIR / dataset_type
        output_dir.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            field for field in records[0]
            if not field.startswith("__")
        ]

        rejected_fieldnames = fieldnames + [
            "rejection_reasons"
        ]

        export_csv(
            output_dir / "cleaned_records.csv",
            cleaned,
            fieldnames
        )

        export_csv(
            output_dir / "duplicate_records.csv",
            duplicates,
            fieldnames
        )

        export_csv(
            output_dir / "rejected_records.csv",
            rejected,
            rejected_fieldnames
        )

        report = generate_report(
            len(records),
            cleaned,
            duplicates,
            rejected,
            missing_data,
            skipped_rows
        )

        print("\n" + report)

        report_path = output_dir / "data_quality_report.txt"

        with report_path.open("w", encoding="utf-8") as file:
            file.write(report)

        print(
            f"\nAll output files saved in: {output_dir.resolve()}"
        )

    except (
        FileNotFoundError,
        PermissionError,
        ValueError,
        csv.Error,
        OSError,
        UnicodeDecodeError
    ) as error:
        print(f"\nPROCESSING ERROR: {error}")


# ==================================================
# 19. APPLICATION ENTRY POINT
# ==================================================

if __name__ == "__main__":
    main()
