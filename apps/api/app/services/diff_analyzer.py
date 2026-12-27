from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models.schemas import DiffFileInput

HUNK_HEADER_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,\d+)?\s+@@")


@dataclass
class ParsedLine:
    line_number: int
    diff_position: int
    content: str
    kind: str  # "add" | "context"


@dataclass
class ParsedFileDiff:
    path: str
    status: str
    raw_patch: str
    added_lines: list[ParsedLine] = field(default_factory=list)
    valid_line_numbers: set[int] = field(default_factory=set)
    line_to_position: dict[int, int] = field(default_factory=dict)


def parse_unified_diff(file_input: DiffFileInput) -> ParsedFileDiff:
    """Parses a unified diff and maps new-file line numbers to GitHub diff positions."""
    parsed = ParsedFileDiff(
        path=file_input.path,
        status=file_input.status,
        raw_patch=file_input.patch or "",
    )

    lines = parsed.raw_patch.splitlines()
    has_hunk_header = any(HUNK_HEADER_RE.match(line) for line in lines)

    current_new_line = 0
    position = 0

    for raw in lines:
        match = HUNK_HEADER_RE.match(raw)
        if match:
            current_new_line = int(match.group(1))
            position += 1
            continue

        if has_hunk_header:
            if raw.startswith("+++") or raw.startswith("---"):
                continue
            position += 1
            if raw.startswith("+"):
                content = raw[1:]
                parsed.added_lines.append(
                    ParsedLine(line_number=current_new_line, diff_position=position, content=content, kind="add")
                )
                parsed.valid_line_numbers.add(current_new_line)
                parsed.line_to_position[current_new_line] = position
                current_new_line += 1
            elif raw.startswith("-"):
                continue
            else:
                content = raw[1:] if raw.startswith(" ") else raw
                parsed.valid_line_numbers.add(current_new_line)
                parsed.line_to_position[current_new_line] = position
                current_new_line += 1
        else:
            # Plain code snippet pasted without @@ hunk headers
            current_new_line += 1
            position += 1
            content = raw[1:] if raw.startswith("+") and not raw.startswith("+++") else raw
            parsed.added_lines.append(
                ParsedLine(line_number=current_new_line, diff_position=position, content=content, kind="add")
            )
            parsed.valid_line_numbers.add(current_new_line)
            parsed.line_to_position[current_new_line] = position

    return parsed


def parse_all_diffs(files: list[DiffFileInput]) -> list[ParsedFileDiff]:
    return [parse_unified_diff(f) for f in files if f.status != "deleted"]


def chunk_diffs(parsed_files: list[ParsedFileDiff], max_chars: int = 12_000) -> list[list[ParsedFileDiff]]:
    """Splits parsed diffs into token-friendly review units."""
    chunks: list[list[ParsedFileDiff]] = []
    current: list[ParsedFileDiff] = []
    current_size = 0

    for pf in parsed_files:
        size = len(pf.raw_patch) + len(pf.path) + 64
        if current and current_size + size > max_chars:
            chunks.append(current)
            current = []
            current_size = 0
        current.append(pf)
        current_size += size

    if current:
        chunks.append(current)
    return chunks
