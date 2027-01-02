"""Bytes of a CSV file -> [(line number, {column: text})]. No database access."""
import csv
import io

from lrb.core.exceptions import AppValidationError

COLUMNS = ("name", "sku", "price", "barcode", "tax_class", "category")
MAX_BYTES = 1024 * 1024
MAX_ROWS = 1000


def _bad(message: str):
    raise AppValidationError(message=message, field="file")


def parse_product_csv(*, file) -> list[tuple[int, dict]]:
    if not file.name.lower().endswith(".csv"):
        _bad("Upload a .csv file. In Excel choose Save As, then CSV UTF-8.")
    if file.size > MAX_BYTES:
        _bad("The file must be 1 MB or smaller.")
    file.seek(0)
    try:
        text = file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        _bad("Save the file as CSV UTF-8 and upload it again.")

    first = text.split("\n", 1)[0]
    delimiter = ";" if ";" in first and "," not in first else ","
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    try:
        header = [h.strip().lower().replace(" ", "_") for h in next(reader, [])]
        if not {"name", "sku", "price"} <= set(header):
            _bad("The first row must have the columns name, sku and price.")
        if len(header) != len(set(header)):
            _bad("A column appears twice in the first row.")
        rows = []
        for cells in reader:
            if not any(c.strip() for c in cells):
                continue
            row = dict(zip(header, (c.strip() for c in cells)))
            rows.append((reader.line_num, {c: row.get(c, "") for c in COLUMNS}))
            if len(rows) > MAX_ROWS:
                _bad(f"Import at most {MAX_ROWS} products at a time.")
    except csv.Error:
        _bad("The file could not be read as CSV.")
    if not rows:
        _bad("The file has no product rows.")
    return rows
