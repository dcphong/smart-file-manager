from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum, auto
from functools import partial

from anyio import Path


class EntryType(StrEnum):
    FILE = auto()
    DIR = auto()
    SYMLINK = auto()


class ActionType(StrEnum):
    MOVE = auto()
    RENAME = auto()
    COPY = auto()
    DELETE = auto()
    UNZIP = auto()


@dataclass(frozen=True, slots=True)
class FileInfo:
    path: Path
    relative_path: str
    name: str
    size: int
    mtime_ns: int
    entry_type: EntryType = EntryType.FILE
    inode: int = 0
    sha256: str | None = None

    @property
    def extension(self) -> str:
        return self.path.suffix.lower()

    @property
    def is_dir(self) -> bool:
        return self.entry_type is EntryType.DIR


@dataclass(slots=True)
class DuplicateGroup:
    sha256: str
    size: int
    files: list[FileInfo] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.files)

    @property
    def wasted_bytes(self) -> int:
        return self.size * max(len(self.files) - 1, 0)


@dataclass(frozen=True, slots=True)
class ActionRecord:
    action_type: ActionType
    source_path: str
    target_path: str | None = None
    batch_id: str = ""
    created_at: datetime = field(default_factory=partial(datetime.now, UTC))
    id: int | None = None
