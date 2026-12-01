from datetime import UTC, datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_current_admin
from app.db.firebase import get_rtdb_ref
from app.schemas.academics import (
    AcademicClassCreate,
    AcademicPeriodCreate,
    AcademicProgramCreate,
    AcademicYearCreate,
    CourseCreate,
    ExaminationSessionCreate,
)

router = APIRouter(prefix="/api/admin", tags=["admin-academics"])


def _list_collection(path: str) -> list[dict]:
    data = get_rtdb_ref(path).get() or {}
    return [{"id": k, **v} for k, v in data.items()]


@router.get("/academic-years")
async def list_academic_years(_: tuple[str, dict] = Depends(get_current_admin)) -> list[dict]:
    return sorted(_list_collection("academicYears"), key=lambda x: x.get("name", ""), reverse=True)


@router.post("/academic-years", status_code=status.HTTP_201_CREATED)
async def create_academic_year(
    payload: AcademicYearCreate,
    _: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    existing = _list_collection("academicYears")
    if any(y.get("name") == payload.name for y in existing):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Academic year already exists")
    yid = str(uuid.uuid4())
    item = {
        "name": payload.name,
        "start_date": payload.start_date.isoformat() if payload.start_date else None,
        "end_date": payload.end_date.isoformat() if payload.end_date else None,
        "is_active": payload.is_active,
        "created_at": datetime.now(UTC).isoformat(),
    }
    get_rtdb_ref(f"academicYears/{yid}").set(item)
    return {"id": yid, **item}


@router.get("/programs")
async def list_programs(_: tuple[str, dict] = Depends(get_current_admin)) -> list[dict]:
    return sorted(_list_collection("programs"), key=lambda x: x.get("name", ""))


@router.post("/programs", status_code=status.HTTP_201_CREATED)
async def create_program(
    payload: AcademicProgramCreate,
    _: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    existing = _list_collection("programs")
    if any(p.get("name") == payload.name for p in existing):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Program already exists")
    pid = str(uuid.uuid4())
    item = {
        "name": payload.name,
        "description": payload.description,
        "is_active": payload.is_active,
        "created_at": datetime.now(UTC).isoformat(),
    }
    get_rtdb_ref(f"programs/{pid}").set(item)
    return {"id": pid, **item}


@router.get("/classes")
async def list_classes(_: tuple[str, dict] = Depends(get_current_admin)) -> list[dict]:
    return _list_collection("classes")


@router.post("/classes", status_code=status.HTTP_201_CREATED)
async def create_class(
    payload: AcademicClassCreate,
    _: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    cid = str(uuid.uuid4())
    item = {
        "academic_year_id": str(payload.academic_year_id),
        "program_id": str(payload.academic_program_id),
        "study_year": payload.study_year,
        "class_name": payload.class_name,
        "section": payload.section,
        "group_name": payload.group_name,
        "created_at": datetime.now(UTC).isoformat(),
    }
    get_rtdb_ref(f"classes/{cid}").set(item)
    return {"id": cid, **item}


@router.get("/periods")
async def list_periods(_: tuple[str, dict] = Depends(get_current_admin)) -> list[dict]:
    return sorted(_list_collection("academicPeriods"), key=lambda x: x.get("sequence_number", 0))


@router.post("/periods", status_code=status.HTTP_201_CREATED)
async def create_period(
    payload: AcademicPeriodCreate,
    _: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    pid = str(uuid.uuid4())
    item = {
        "academic_year_id": str(payload.academic_year_id),
        "program_id": str(payload.academic_program_id),
        "study_year": payload.study_year,
        "code": payload.code,
        "label": payload.label,
        "sequence_number": payload.sequence_number,
        "is_active": payload.is_active,
    }
    get_rtdb_ref(f"academicPeriods/{pid}").set(item)
    return {"id": pid, **item}


@router.get("/examination-sessions")
async def list_examination_sessions(_: tuple[str, dict] = Depends(get_current_admin)) -> list[dict]:
    return _list_collection("examinationSessions")


@router.post("/examination-sessions", status_code=status.HTTP_201_CREATED)
async def create_examination_session(
    payload: ExaminationSessionCreate,
    _: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    sid = str(uuid.uuid4())
    item = payload.model_dump()
    get_rtdb_ref(f"examinationSessions/{sid}").set(item)
    return {"id": sid, **item}


@router.get("/courses")
async def list_courses(_: tuple[str, dict] = Depends(get_current_admin)) -> list[dict]:
    return sorted(_list_collection("courses"), key=lambda x: x.get("name", ""))


@router.post("/courses", status_code=status.HTTP_201_CREATED)
async def create_course(
    payload: CourseCreate,
    _: tuple[str, dict] = Depends(get_current_admin),
) -> dict:
    cid = str(uuid.uuid4())
    item = payload.model_dump()
    get_rtdb_ref(f"courses/{cid}").set(item)
    return {"id": cid, **item}
