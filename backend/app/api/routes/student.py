from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.api.deps import get_current_student
from app.core.config import get_settings
from app.db.firebase import get_rtdb_ref
from app.services.pdf.renderer import render_bulletin_pdf

router = APIRouter(prefix="/api/student", tags=["student"])
settings = get_settings()


@router.get("/me")
async def get_student_profile(
    current: tuple[str, dict, dict] = Depends(get_current_student),
) -> dict:
    student_id, student, account = current
    return {
        "id": student_id,
        "matricule": student.get("matricule"),
        "matricule_progres": student.get("matricule_progres"),
        "first_name": student.get("first_name"),
        "last_name": student.get("last_name"),
        "gender": student.get("gender"),
        "bac_series": student.get("bac_series"),
        "must_change_password": account.get("must_change_password", False),
    }


@router.get("/semesters")
async def list_student_semesters(
    current: tuple[str, dict, dict] = Depends(get_current_student),
) -> list[dict]:
    student_id, _, _ = current
    attempt_ids = get_rtdb_ref(f"indexes/studentAttempts/{student_id}").get() or {}
    if not attempt_ids:
        return []

    years = get_rtdb_ref("academicYears").get() or {}
    programs = get_rtdb_ref("programs").get() or {}
    classes = get_rtdb_ref("classes").get() or {}
    periods = get_rtdb_ref("academicPeriods").get() or {}
    sessions = get_rtdb_ref("examinationSessions").get() or {}

    results: list[dict] = []
    for att_id in attempt_ids:
        att = get_rtdb_ref(f"semesterAttempts/{att_id}").get()
        if not att:
            continue
        cls = classes.get(att.get("class_id", ""), {})
        yr = years.get(att.get("academic_year_id", ""), {})
        prog = programs.get(cls.get("program_id", ""), {})
        per = periods.get(att.get("period_id", ""), {})
        sess = sessions.get(att.get("session_id", ""), {})
        res = get_rtdb_ref(f"semesterResults/{att_id}").get() or {}

        results.append(
            {
                "semester_attempt_id": att_id,
                "academic_year": yr.get("name", ""),
                "program": prog.get("name", ""),
                "study_year": cls.get("study_year", ""),
                "class_name": cls.get("class_name", ""),
                "section": cls.get("section"),
                "group_name": cls.get("group_name"),
                "semester_code": per.get("code", ""),
                "semester_label": per.get("label", ""),
                "session_name": sess.get("name", ""),
                "average": res.get("average"),
                "earned_credits": res.get("earned_credits"),
                "decision": res.get("decision"),
            }
        )
    return results


@router.get("/semesters/{semester_attempt_id}/bulletin")
async def download_student_bulletin(
    semester_attempt_id: str,
    current: tuple[str, dict, dict] = Depends(get_current_student),
) -> Response:
    student_id, student, _ = current
    att = get_rtdb_ref(f"semesterAttempts/{semester_attempt_id}").get()
    if not att or att.get("student_id") != student_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Semester record not found")

    cls = get_rtdb_ref(f"classes/{att.get('class_id', '')}").get() or {}
    yr = get_rtdb_ref(f"academicYears/{att.get('academic_year_id', '')}").get() or {}
    per = get_rtdb_ref(f"academicPeriods/{att.get('period_id', '')}").get() or {}
    sess = get_rtdb_ref(f"examinationSessions/{att.get('session_id', '')}").get() or {}
    res = get_rtdb_ref(f"semesterResults/{semester_attempt_id}").get() or {}

    grades_map = get_rtdb_ref(f"grades/{semester_attempt_id}").get() or {}
    class_courses = get_rtdb_ref(f"classCourses/{att.get('class_id', '')}/{att.get('period_id', '')}").get() or {}
    all_courses = get_rtdb_ref("courses").get() or {}

    courses_ctx = []
    for cid, g in grades_map.items():
        cc = class_courses.get(cid, {})
        c_info = all_courses.get(cid, {})
        mark = g.get("mark")
        g_status = g.get("grade_status")
        courses_ctx.append(
            {
                "ue": "",
                "course_name": c_info.get("name", cid),
                "mark_display": f"{float(mark):.2f}" if mark is not None else (g_status or "-"),
                "coefficient": f"{float(cc.get('coefficient', 1.0)):g}",
                "credit_value": f"{float(cc.get('credit_value', 0.0)):g}",
                "status_display": g_status or ("Validé" if mark is not None and float(mark) >= 10 else ""),
            }
        )

    context = {
        "institution_name": settings.institution_name,
        "institution_name_ar": "المعهد الوطني للتكوين العالي",
        "institution_logo_url": None,
        "academic_year": yr.get("name", ""),
        "class_label": f"{cls.get('study_year', '')} - {cls.get('class_name', '')}".strip(" -"),
        "student": student,
        "semester_label": per.get("label", ""),
        "session_label": sess.get("name", ""),
        "courses": courses_ctx,
        "summary": {
            "average": f"{float(res['average']):.2f}" if res.get("average") is not None else "-",
            "earned_credits": f"{float(res['earned_credits']):g}" if res.get("earned_credits") is not None else "-",
            "decision": res.get("decision") or "-",
            "appreciation": "",
        },
    }

    pdf_bytes = await render_bulletin_pdf(context)
    filename = f"bulletin_{student.get('matricule', 'student')}_{per.get('code', 'sem')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )
