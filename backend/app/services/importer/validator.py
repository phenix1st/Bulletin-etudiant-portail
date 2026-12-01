from dataclasses import dataclass, field
from typing import Any

from app.db.firebase import get_rtdb_ref
from app.services.importer.parser import (
    ParsedWorksheet,
    normalize_matricule,
    parse_grade_cell,
)


@dataclass
class RowError:
    row_number: int
    matricule: str | None
    error_type: str
    description: str


@dataclass
class ImportPreview:
    worksheet_name: str
    import_type: str
    total_rows: int
    new_students: int
    existing_students: int
    conflicts: int
    course_names: list[str]
    errors: list[RowError] = field(default_factory=list)


def validate_worksheet_preview(
    *,
    parsed: ParsedWorksheet,
    academic_class_id: str,
    academic_period_id: str | None,
    examination_session_id: str | None,
) -> ImportPreview:
    mat_idx = parsed.column_mapping.get("matricule")
    if mat_idx is None:
        return ImportPreview(
            worksheet_name=parsed.name,
            import_type=parsed.import_type,
            total_rows=len(parsed.rows),
            new_students=0,
            existing_students=0,
            conflicts=0,
            course_names=list(parsed.course_columns.keys()),
            errors=[
                RowError(
                    row_number=parsed.header_row,
                    matricule=None,
                    error_type="missing_column",
                    description="Required 'Matricule' column was not found.",
                )
            ],
        )

    seen_matricules: set[str] = set()
    extracted_matricules: list[str] = []
    errors: list[RowError] = []

    for item in parsed.rows:
        row_num = item["row_number"]
        cells: list[Any] = item["cells"]
        raw_mat = cells[mat_idx] if mat_idx < len(cells) else None
        mat = normalize_matricule(raw_mat)

        if not mat:
            errors.append(
                RowError(
                    row_number=row_num,
                    matricule=None,
                    error_type="missing_matricule",
                    description="Missing matricule.",
                )
            )
            continue

        if mat in seen_matricules:
            errors.append(
                RowError(
                    row_number=row_num,
                    matricule=mat,
                    error_type="duplicate_matricule",
                    description=f"Duplicate matricule '{mat}' in worksheet.",
                )
            )
            continue

        seen_matricules.add(mat)
        extracted_matricules.append(mat)

        for course_name, c_idx in parsed.course_columns.items():
            val = cells[c_idx] if c_idx < len(cells) else None
            _, _, err = parse_grade_cell(val)
            if err:
                errors.append(
                    RowError(
                        row_number=row_num,
                        matricule=mat,
                        error_type="invalid_grade",
                        description=f"{course_name}: {err}",
                    )
                )

    mat_index = get_rtdb_ref("indexes/studentByMatricule").get() or {}
    existing_count = sum(1 for m in extracted_matricules if m in mat_index)
    new_count = len(extracted_matricules) - existing_count

    conflicts = 0
    if parsed.import_type == "detailed_semester" and academic_period_id and examination_session_id:
        enr_index = get_rtdb_ref("indexes/enrollmentByStudentClass").get() or {}
        att_index = get_rtdb_ref("indexes/attemptByKey").get() or {}
        for m in extracted_matricules:
            sid = mat_index.get(m)
            if not sid:
                continue
            eid = enr_index.get(f"{sid}_{academic_class_id}")
            if eid and f"{eid}_{academic_period_id}_{examination_session_id}" in att_index:
                conflicts += 1

    return ImportPreview(
        worksheet_name=parsed.name,
        import_type=parsed.import_type,
        total_rows=len(parsed.rows),
        new_students=new_count,
        existing_students=existing_count,
        conflicts=conflicts,
        course_names=list(parsed.course_columns.keys()),
        errors=errors,
    )
