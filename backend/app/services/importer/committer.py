from datetime import UTC, datetime
from typing import Any
import uuid

from app.db.firebase import get_rtdb_ref
from app.services.audit_service import record_audit_log
from app.services.importer.parser import (
    ParsedWorksheet,
    normalize_matricule,
    parse_grade_cell,
)


def _cell(cells: list[Any], idx: int | None) -> Any:
    if idx is None or idx >= len(cells):
        return None
    return cells[idx]


def _to_float(val: Any) -> float | None:
    if val is None:
        return None
    text = str(val).strip().replace(",", ".")
    if not text or text.lower() in {"nan", "none"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def commit_worksheet_import(
    *,
    parsed: ParsedWorksheet,
    filename: str,
    academic_year_id: str,
    academic_class_id: str,
    academic_period_id: str | None,
    examination_session_id: str | None,
    admin_id: str,
    conflict_policy: str = "skip",
) -> dict:
    import_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()

    mat_idx = parsed.column_mapping.get("matricule")
    if mat_idx is None:
        get_rtdb_ref(f"importBatches/{import_id}").set(
            {
                "filename": filename,
                "import_type": parsed.import_type,
                "status": "failed",
                "total_records": len(parsed.rows),
                "successful_records": 0,
                "failed_records": len(parsed.rows),
                "imported_by": admin_id,
                "created_at": now,
            }
        )
        return {"import_id": import_id, "status": "failed", "total_records": len(parsed.rows), "successful_records": 0, "failed_records": len(parsed.rows)}

    mat_index: dict[str, str] = get_rtdb_ref("indexes/studentByMatricule").get() or {}
    enr_index: dict[str, str] = get_rtdb_ref("indexes/enrollmentByStudentClass").get() or {}
    att_index: dict[str, str] = get_rtdb_ref("indexes/attemptByKey").get() or {}
    existing_courses: dict[str, dict] = get_rtdb_ref("courses").get() or {}

    updates: dict[str, Any] = {}
    course_name_to_id: dict[str, str] = {
        c.get("name", ""): cid for cid, c in existing_courses.items()
    }

    if parsed.import_type == "detailed_semester" and academic_period_id:
        for order_idx, c_name in enumerate(parsed.course_columns.keys()):
            cid = course_name_to_id.get(c_name)
            if not cid:
                cid = str(uuid.uuid4())
                course_name_to_id[c_name] = cid
                updates[f"courses/{cid}"] = {"name": c_name, "code": None, "is_active": True}
            updates[f"classCourses/{academic_class_id}/{academic_period_id}/{cid}"] = {
                "coefficient": 1.0,
                "credit_value": 0.0,
                "display_order": order_idx,
            }

    success_count = 0
    fail_count = 0
    seen_mats: set[str] = set()

    for item in parsed.rows:
        row_num = item["row_number"]
        cells = item["cells"]
        mat = normalize_matricule(_cell(cells, mat_idx))
        if not mat or mat in seen_mats:
            fail_count += 1
            err_id = str(uuid.uuid4())
            updates[f"importErrors/{import_id}/{err_id}"] = {
                "row_number": row_num,
                "matricule": mat,
                "error_type": "invalid_matricule",
                "description": "Missing or duplicate matricule",
            }
            continue
        seen_mats.add(mat)

        student_id = mat_index.get(mat)
        if not student_id:
            student_id = str(uuid.uuid4())
            mat_index[mat] = student_id
            last_name = str(_cell(cells, parsed.column_mapping.get("last_name")) or "").strip() or "N/A"
            first_name = str(_cell(cells, parsed.column_mapping.get("first_name")) or "").strip() or "N/A"
            mat_progres = normalize_matricule(_cell(cells, parsed.column_mapping.get("matricule_progres")))
            gender = _cell(cells, parsed.column_mapping.get("gender"))
            bac = _cell(cells, parsed.column_mapping.get("bac_series"))
            updates[f"students/{student_id}"] = {
                "matricule": mat,
                "matricule_progres": mat_progres,
                "first_name": first_name,
                "last_name": last_name,
                "gender": str(gender).strip() if gender else None,
                "bac_series": str(bac).strip() if bac else None,
                "created_at": now,
                "updated_at": now,
            }
            updates[f"indexes/studentByMatricule/{mat}"] = student_id

        enr_key = f"{student_id}_{academic_class_id}"
        enrollment_id = enr_index.get(enr_key)
        if not enrollment_id:
            enrollment_id = str(uuid.uuid4())
            enr_index[enr_key] = enrollment_id
            updates[f"enrollments/{enrollment_id}"] = {
                "student_id": student_id,
                "class_id": academic_class_id,
                "academic_year_id": academic_year_id,
                "status": "active",
                "enrolled_at": now,
            }
            updates[f"indexes/enrollmentByStudentClass/{enr_key}"] = enrollment_id
            updates[f"indexes/studentEnrollments/{student_id}/{enrollment_id}"] = True

        if parsed.import_type == "annual_ranking":
            rank_val = _to_float(_cell(cells, parsed.column_mapping.get("rank")))
            updates[f"annualSummaries/{enrollment_id}"] = {
                "rank": int(rank_val) if rank_val is not None else None,
                "semester_1_average": _to_float(_cell(cells, parsed.column_mapping.get("s1"))),
                "semester_2_average": _to_float(_cell(cells, parsed.column_mapping.get("s2"))),
                "annual_average": _to_float(_cell(cells, parsed.column_mapping.get("annual_average"))),
                "source_import_id": import_id,
                "updated_at": now,
            }
            success_count += 1
            continue

        if not academic_period_id or not examination_session_id:
            fail_count += 1
            continue

        att_key = f"{enrollment_id}_{academic_period_id}_{examination_session_id}"
        attempt_id = att_index.get(att_key)
        if attempt_id and conflict_policy == "skip":
            continue

        if not attempt_id:
            attempt_id = str(uuid.uuid4())
            att_index[att_key] = attempt_id
            updates[f"semesterAttempts/{attempt_id}"] = {
                "student_id": student_id,
                "enrollment_id": enrollment_id,
                "class_id": academic_class_id,
                "academic_year_id": academic_year_id,
                "period_id": academic_period_id,
                "session_id": examination_session_id,
                "status": "published",
            }
            updates[f"indexes/attemptByKey/{att_key}"] = attempt_id
            updates[f"indexes/studentAttempts/{student_id}/{attempt_id}"] = True

        for c_name, c_idx in parsed.course_columns.items():
            cid = course_name_to_id[c_name]
            mark, g_status, err = parse_grade_cell(_cell(cells, c_idx))
            if err:
                err_id = str(uuid.uuid4())
                updates[f"importErrors/{import_id}/{err_id}"] = {
                    "row_number": row_num,
                    "matricule": mat,
                    "error_type": "invalid_grade",
                    "description": f"{c_name}: {err}",
                }
                continue
            updates[f"grades/{attempt_id}/{cid}"] = {
                "mark": mark,
                "grade_status": g_status,
            }

        dec_raw = _cell(cells, parsed.column_mapping.get("decision"))
        updates[f"semesterResults/{attempt_id}"] = {
            "total": _to_float(_cell(cells, parsed.column_mapping.get("total"))),
            "average": _to_float(_cell(cells, parsed.column_mapping.get("average"))),
            "earned_credits": _to_float(_cell(cells, parsed.column_mapping.get("earned_credits"))),
            "decision": str(dec_raw).strip() if dec_raw is not None else None,
        }
        success_count += 1

    updates[f"importBatches/{import_id}"] = {
        "filename": filename,
        "import_type": parsed.import_type,
        "status": "completed",
        "total_records": len(parsed.rows),
        "successful_records": success_count,
        "failed_records": fail_count,
        "imported_by": admin_id,
        "created_at": now,
    }

    get_rtdb_ref("/").update(updates)
    record_audit_log(
        actor_id=admin_id,
        actor_role="admin",
        action="excel_import_committed",
        entity_type="import_batch",
        entity_id=import_id,
        metadata={
            "filename": filename,
            "worksheet": parsed.name,
            "successful_records": success_count,
            "failed_records": fail_count,
        },
    )
    return {
        "import_id": import_id,
        "status": "completed",
        "total_records": len(parsed.rows),
        "successful_records": success_count,
        "failed_records": fail_count,
    }
