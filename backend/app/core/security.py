from pathlib import Path


class PathSecurityError(ValueError):
    """Ném ra khi đường dẫn vượt khỏi thư mục gốc được cấp phép."""


def safe_resolve_path(root_dir: Path, target_path: str | Path) -> Path:
    if "\x00" in str(target_path):
        raise PathSecurityError("Path contains null byte")

    resolved_root = root_dir.resolve()
    resolved_target = (resolved_root / target_path).resolve()

    if not resolved_target.is_relative_to(resolved_root):
        raise PathSecurityError(f"Path escapes root directory: {target_path}")

    return resolved_target


def validate_zip_member(extract_dir: Path, member_name: str) -> Path:
    if member_name.startswith(("/", "\\")) or Path(member_name).is_absolute():
        raise PathSecurityError(f"Zip entry uses absolute path: {member_name}")

    return safe_resolve_path(extract_dir, member_name)
