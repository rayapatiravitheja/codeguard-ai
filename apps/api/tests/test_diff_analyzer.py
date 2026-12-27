from app.models.schemas import DiffFileInput
from app.services.diff_analyzer import chunk_diffs, parse_unified_diff


def test_parse_unified_diff_tracks_new_line_numbers():
    patch = "\n".join(
        [
            "@@ -10,3 +20,4 @@",
            " const a = 1;",
            "-const oldVal = 2;",
            "+const newVal = 3;",
            "+const added = 4;",
        ]
    )
    pf = parse_unified_diff(DiffFileInput(path="src/index.ts", patch=patch))
    assert [line.line_number for line in pf.added_lines] == [21, 22]
    assert 20 in pf.valid_line_numbers
    assert pf.line_to_position[21] == 4


def test_parse_plain_code_without_hunk_headers():
    pf = parse_unified_diff(DiffFileInput(path="app.py", patch="x = 1\ny = 2"))
    assert len(pf.added_lines) == 2
    assert pf.added_lines[0].line_number == 1
    assert pf.added_lines[1].line_number == 2


def test_chunk_diffs_splits_large_batches():
    files = [
        parse_unified_diff(DiffFileInput(path=f"f{i}.ts", patch="a" * 500))
        for i in range(4)
    ]
    chunks = chunk_diffs(files, max_chars=900)
    assert len(chunks) >= 2
