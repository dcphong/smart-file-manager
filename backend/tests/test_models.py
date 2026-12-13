from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from app.core.models import ActionRecord, ActionType, DuplicateGroup, FileInfo


def test_file_info_immutable_and_properties() -> None:
    info = FileInfo(
        path=Path("/data/Reports/Q4.PDF"),
        relative_path="Reports/Q4.PDF",
        name="Q4.PDF",
        size=1024,
        mtime_ns=1_700_000_000,
    )

    assert info.entry_type == "file"
    assert info.extension == ".pdf"
    assert not info.is_dir

    with pytest.raises(FrozenInstanceError):
        info.size = 2048  # type: ignore[misc]

    hashed = replace(info, sha256="deadbeef")
    assert hashed.sha256 == "deadbeef"
    assert info.sha256 is None


def test_duplicate_group_wasted_bytes() -> None:
    f1 = FileInfo(Path("/a.bin"), "a.bin", "a.bin", size=500, mtime_ns=1)
    f2 = FileInfo(Path("/b.bin"), "b.bin", "b.bin", size=500, mtime_ns=2)
    f3 = FileInfo(Path("/c.bin"), "c.bin", "c.bin", size=500, mtime_ns=3)

    group = DuplicateGroup(sha256="abc", size=500, files=[f1, f2, f3])

    assert group.count == 3
    assert group.wasted_bytes == 1000


def test_action_record_default_timestamp() -> None:
    rec = ActionRecord(action_type=ActionType.RENAME, source_path="old.txt", target_path="new.txt")
    assert rec.action_type == "rename"
    assert rec.created_at.tzinfo is not None
