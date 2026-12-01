from app.services.importer.parser import (
    normalize_matricule,
    parse_grade_cell,
    parse_worksheet,
)


def test_normalize_matricule_preserves_leading_zeros() -> None:
    assert normalize_matricule("001234") == "001234"
    assert normalize_matricule(232331001234.0) == "232331001234"
    assert normalize_matricule("  ") is None


def test_parse_grade_cell_distinguishes_abs_and_numeric() -> None:
    assert parse_grade_cell("Abs") == (None, "ABS", None)
    assert parse_grade_cell("14,50") == (14.5, None, None)
    assert parse_grade_cell("00.00") == (0.0, None, None)
    mark, status, err = parse_grade_cell("invalid")
    assert mark is None and status is None and err is not None


def test_parse_worksheet_detects_detailed_and_ranking_formats() -> None:
    detailed_rows = [
        ["Institut Supérieur"],
        [],
        ["N°", "Matricule", "Nom", "Prénom", "Anatomie", "MG", "Decision"],
        [1, "23001", "Benali", "Sara", "14.50", "14.50", "Admis"],
    ]
    detailed = parse_worksheet("PV Semestre 5", detailed_rows)
    assert detailed.import_type == "detailed_semester"
    assert detailed.header_row == 3
    assert "Anatomie" in detailed.course_columns
    assert len(detailed.rows) == 1

    ranking_rows = [
        ["Rank", "Matricule", "Nom", "S1", "S2", "Year Average"],
        [1, "23001", "Benali Sara", 14.5, 15.0, 14.75],
    ]
    ranking = parse_worksheet("Ranking", ranking_rows)
    assert ranking.import_type == "annual_ranking"
    assert len(ranking.course_columns) == 0
    assert len(ranking.rows) == 1
