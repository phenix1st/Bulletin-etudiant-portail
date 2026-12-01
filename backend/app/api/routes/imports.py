from datetime import UTC, datetime
from pathlib import Path
import tempfile
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.api.deps import get_current_admin
from app.core.security import generate_temporary_password, hash_password
from app.db.firebase import get_rtdb_ref
from app.services.importer.committer import commit_worksheet_import
from app.services.importer.parser import parse_worksheet, read_workbook_sheets
from app.services.importer.validator import validate_worksheet_preview

router = APIRouter(prefix="/api/admin/imports", tags=["admin-imports"])

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB


async def _save_temp_excel(file: UploadFile) -> Path:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in {".xls", ".xlsx"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .xls and .xlsx files are supported",
        )
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 15 MB limit",
        )
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(content)
    tmp.close()
    return Path(tmp.name)


@router.post("/preview")
async def preview_import(
    file: UploadFile = File(...),
    academic_class_id: str = Form(...),
    academic_period_id: str | None = Form(default=None),
    examination_session_id: str | None = Form(default=None),
    worksheet_name: str | None = Form(default=None),
    _: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    tmp_path = await _save_temp_excel(file)
    try:
        sheets = read_workbook_sheets(tmp_path)
        target_name = worksheet_name or next(iter(sheets.keys()))
        if target_name not in sheets:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Worksheet not found")
        parsed = parse_worksheet(target_name, sheets[target_name])
        preview = validate_worksheet_preview(
            parsed=parsed,
            academic_class_id=academic_class_id,
            academic_period_id=academic_period_id,
            examination_session_id=examination_session_id,
        )
        return {
            "worksheets": list(sheets.keys()),
            "selected_worksheet": preview.worksheet_name,
            "import_type": preview.import_type,
            "total_rows": preview.total_rows,
            "new_students": preview.new_students,
            "existing_students": preview.existing_students,
            "conflicts": preview.conflicts,
            "course_names": preview.course_names,
            "errors": [
                {
                    "row_number": e.row_number,
                    "matricule": e.matricule,
                    "error_type": e.error_type,
                    "description": e.description,
                }
                for e in preview.errors
            ],
        }
    finally:
        tmp_path.unlink(missing_ok=True)


@router.post("/confirm")
async def confirm_import(
    file: UploadFile = File(...),
    academic_year_id: str = Form(...),
    academic_class_id: str = Form(...),
    academic_period_id: str | None = Form(default=None),
    examination_session_id: str | None = Form(default=None),
    worksheet_name: str | None = Form(default=None),
    conflict_policy: str = Form(default="skip"),
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    admin_id, _ = current_admin
    if conflict_policy not in {"skip", "update"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid conflict_policy")
    tmp_path = await _save_temp_excel(file)
    try:
        sheets = read_workbook_sheets(tmp_path)
        target_name = worksheet_name or next(iter(sheets.keys()))
        if target_name not in sheets:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Worksheet not found")
        parsed = parse_worksheet(target_name, sheets[target_name])
        return commit_worksheet_import(
            parsed=parsed,
            filename=file.filename or "upload.xlsx",
            academic_year_id=academic_year_id,
            academic_class_id=academic_class_id,
            academic_period_id=academic_period_id,
            examination_session_id=examination_session_id,
            admin_id=admin_id,
            conflict_policy=conflict_policy,
        )
    finally:
        tmp_path.unlink(missing_ok=True)


@router.get("/history")
async def list_import_history(_: tuple[str, dict] = Depends(get_current_admin)) -> list[dict]:
    batches = get_rtdb_ref("importBatches").get() or {}
    items = [{"id": k, **v} for k, v in batches.items()]
    return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)[:50]


@router.get("/{import_id}/errors")
async def list_import_errors(
    import_id: str,
    _: tuple[str, dict] = Depends(get_current_admin),
) -> list[dict]:
    errs = get_rtdb_ref(f"importErrors/{import_id}").get() or {}
    items = list(errs.values())
    return sorted(items, key=lambda x: x.get("row_number", 0))


@router.post("/auto-import")
async def auto_import_workbook(
    file: UploadFile = File(...),
    conflict_policy: str = Form(default="skip"),
    current_admin: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    """Zero-config import: extracts metadata from workbook, imports all worksheets,
    and generates temporary passwords ONLY for newly created students.
    """
    admin_id, _ = current_admin
    tmp_path = await _save_temp_excel(file)
    try:
        sheets = read_workbook_sheets(tmp_path)
        now = datetime.now(UTC).isoformat()

        # Ensure default academic year, program, class, and session exist
        years = get_rtdb_ref("academicYears").get() or {}
        year_id = next(iter(years.keys()), None)
        if not year_id:
            year_id = str(uuid.uuid4())
            get_rtdb_ref(f"academicYears/{year_id}").set(
                {"name": "2026/2027", "is_active": True, "created_at": now}
            )

        programs = get_rtdb_ref("programs").get() or {}
        program_id = next(iter(programs.keys()), None)
        if not program_id:
            program_id = str(uuid.uuid4())
            get_rtdb_ref(f"programs/{program_id}").set(
                {"name": "Formation", "is_active": True, "created_at": now}
            )

        classes = get_rtdb_ref("classes").get() or {}
        class_id = next(iter(classes.keys()), None)
        if not class_id:
            class_id = str(uuid.uuid4())
            get_rtdb_ref(f"classes/{class_id}").set(
                {
                    "academic_year_id": year_id,
                    "program_id": program_id,
                    "study_year": "Année",
                    "class_name": Path(file.filename or "Classe").stem[:60],
                    "created_at": now,
                }
            )

        sessions = get_rtdb_ref("examinationSessions").get() or {}
        session_id = next(iter(sessions.keys()), None)
        if not session_id:
            session_id = str(uuid.uuid4())
            get_rtdb_ref(f"examinationSessions/{session_id}").set(
                {"name": "Session Normale", "code": "NORMALE", "is_active": True}
            )

        periods = get_rtdb_ref("academicPeriods").get() or {}
        sheet_results = []

        for idx, (sheet_name, rows) in enumerate(sheets.items(), start=1):
            parsed = parse_worksheet(sheet_name, rows)
            period_id = next(
                (pid for pid, p in periods.items() if p.get("label") == sheet_name),
                None,
            )
            if not period_id and parsed.import_type == "detailed_semester":
                period_id = str(uuid.uuid4())
                p_obj = {
                    "academic_year_id": year_id,
                    "program_id": program_id,
                    "study_year": "Année",
                    "code": f"S{idx}",
                    "label": sheet_name,
                    "sequence_number": idx,
                    "is_active": True,
                }
                get_rtdb_ref(f"academicPeriods/{period_id}").set(p_obj)
                periods[period_id] = p_obj

            res = commit_worksheet_import(
                parsed=parsed,
                filename=file.filename or "upload.xlsx",
                academic_year_id=year_id,
                academic_class_id=class_id,
                academic_period_id=period_id,
                examination_session_id=session_id,
                admin_id=admin_id,
                conflict_policy=conflict_policy,
            )
            sheet_results.append({"worksheet": sheet_name, **res})

        # Generate passwords ONLY for students without an existing account
        students = get_rtdb_ref("students").get() or {}
        accounts = get_rtdb_ref("studentAccounts").get() or {}
        acc_updates: dict = {}
        new_credentials: list[dict[str, str]] = []

        for sid, stu in students.items():
            if sid in accounts and not accounts[sid].get("is_deleted"):
                continue
            temp_pwd = generate_temporary_password()
            acc_updates[f"studentAccounts/{sid}"] = {
                "password_hash": hash_password(temp_pwd),
                "is_active": True,
                "is_deleted": False,
                "must_change_password": True,
                "last_login": None,
                "deleted_at": None,
                "created_at": now,
                "updated_at": now,
            }
            new_credentials.append(
                {
                    "matricule": stu.get("matricule", ""),
                    "full_name": f"{stu.get('last_name', '')} {stu.get('first_name', '')}".strip(),
                    "temporary_password": temp_pwd,
                }
            )

        if acc_updates:
            get_rtdb_ref("/").update(acc_updates)

        return {
            "worksheets": sheet_results,
            "new_accounts_created": len(new_credentials),
            "credentials": new_credentials,
        }
    finally:
        tmp_path.unlink(missing_ok=True)
