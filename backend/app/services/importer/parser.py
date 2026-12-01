from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any

import openpyxl
import xlrd

IDENTITY_ALIASES: dict[str, set[str]] = {
    "matricule": {"matricule", "mat", "id", "code etudiant"},
    "matricule_progres": {"matricule progres", "mat progres", "progres"},
    "last_name": {"nom", "last name", "nom de famille"},
    "first_name": {"prenom", "prénom", "first name"},
    "gender": {"sexe", "genre", "gender"},
    "bac_series": {"serie bac", "série bac", "bac"},
    "situation": {"situation", "statut"},
    "section": {"section"},
    "group_name": {"groupe", "group"},
}

RESULT_ALIASES: dict[str, set[str]] = {
    "total": {"total", "somme"},
    "average": {"mg", "moyenne", "moyenne generale", "moyenne générale", "average"},
    "earned_credits": {"credits", "crédits", "credit"},
    "decision": {"decision", "décision", "obs", "observation"},
    "rank": {"rank", "rang", "classement"},
    "s1": {"s1", "semestre 1", "moyenne s1"},
    "s2": {"s2", "semestre 2", "moyenne s2"},
    "annual_average": {"year average", "moyenne annuelle", "ma"},
}

IGNORE_COLUMNS = {"n°", "no", "num", "index", "#"}


def normalize_header(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_matricule(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", ""}:
        return None
    if text.endswith(".0") and text[:-2].isdigit():
        text = text[:-2]
    return text


def parse_grade_cell(value: Any) -> tuple[float | None, str | None, str | None]:
    """Return (numeric_mark, grade_status, error_message)."""
    if value is None:
        return None, None, None
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none"}:
        return None, None, None
    upper = text.upper()
    if upper in {"ABS", "ABSENT", "ABJ", "ABI", "DISP", "EXEMPT"}:
        return None, upper, None
    normalized = text.replace(",", ".")
    try:
        mark = float(normalized)
        return mark, None, None
    except ValueError:
        return None, None, f"Invalid grade value: '{text}'"


@dataclass
class ParsedWorksheet:
    name: str
    header_row: int
    import_type: str  # "detailed_semester" | "annual_ranking"
    column_mapping: dict[str, int]
    course_columns: dict[str, int]
    rows: list[dict[str, Any]] = field(default_factory=list)


def _read_xls_sheets(file_path: Path) -> dict[str, list[list[Any]]]:
    wb = xlrd.open_workbook(str(file_path), formatting_info=False)
    sheets: dict[str, list[list[Any]]] = {}
    for sheet in wb.sheets():
        rows = [sheet.row_values(r) for r in range(sheet.nrows)]
        sheets[sheet.name] = rows
    return sheets


def _read_xlsx_sheets(file_path: Path) -> dict[str, list[list[Any]]]:
    wb = openpyxl.load_workbook(str(file_path), data_only=True, read_only=True)
    sheets: dict[str, list[list[Any]]] = {}
    try:
        for name in wb.sheetnames:
            ws = wb[name]
            rows = [list(r) for r in ws.iter_rows(values_only=True)]
            sheets[name] = rows
    finally:
        wb.close()
    return sheets


def read_workbook_sheets(file_path: Path) -> dict[str, list[list[Any]]]:
    suffix = file_path.suffix.lower()
    if suffix == ".xls":
        return _read_xls_sheets(file_path)
    if suffix == ".xlsx":
        return _read_xlsx_sheets(file_path)
    raise ValueError(f"Unsupported file extension: {suffix}")


def detect_header_row(rows: list[list[Any]]) -> int:
    for idx, row in enumerate(rows[:40]):
        normalized = [normalize_header(c) for c in row]
        if any(c in IDENTITY_ALIASES["matricule"] for c in normalized):
            return idx
    raise ValueError("Could not detect header row containing 'Matricule'")


def parse_worksheet(name: str, rows: list[list[Any]]) -> ParsedWorksheet:
    header_idx = detect_header_row(rows)
    headers = rows[header_idx]

    col_map: dict[str, int] = {}
    course_cols: dict[str, int] = {}

    for col_idx, raw_h in enumerate(headers):
        norm = normalize_header(raw_h)
        if not norm or norm in IGNORE_COLUMNS:
            continue

        matched = False
        for field_name, aliases in IDENTITY_ALIASES.items():
            if norm in aliases and field_name not in col_map:
                col_map[field_name] = col_idx
                matched = True
                break
        if matched:
            continue

        for field_name, aliases in RESULT_ALIASES.items():
            if norm in aliases and field_name not in col_map:
                col_map[field_name] = col_idx
                matched = True
                break
        if matched:
            continue

        course_cols[str(raw_h).strip()] = col_idx

    is_ranking = (
        ("s1" in col_map or "s2" in col_map or "annual_average" in col_map)
        and len(course_cols) == 0
    )
    import_type = "annual_ranking" if is_ranking else "detailed_semester"

    data_rows: list[dict[str, Any]] = []
    for r_idx in range(header_idx + 1, len(rows)):
        row = rows[r_idx]
        if not any(cell is not None and str(cell).strip() != "" for cell in row):
            continue
        data_rows.append({"row_number": r_idx + 1, "cells": row})

    return ParsedWorksheet(
        name=name,
        header_row=header_idx + 1,
        import_type=import_type,
        column_mapping=col_map,
        course_columns=course_cols,
        rows=data_rows,
    )
