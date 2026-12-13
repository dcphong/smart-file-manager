from pathlib import Path

import pytest

from app.core.security import PathSecurityError, safe_resolve_path, validate_zip_member


def test_safe_resolve_valid_path(tmp_path: Path) -> None:
    result = safe_resolve_path(tmp_path, "assets/app.js")
    assert result == (tmp_path / "assets" / "app.js").resolve()


@pytest.mark.parametrize(
    "malicious_path",
    [
        "../secret.txt",
        "assets/../../secret.txt",
        "/etc/passwd",
        r"C:\Windows\System32\drivers\etc\hosts",
        "index.html\x00.png",
    ],
)
def test_safe_resolve_blocks_traversal(tmp_path: Path, malicious_path: str) -> None:
    with pytest.raises(PathSecurityError):
        safe_resolve_path(tmp_path, malicious_path)


def test_validate_zip_member_blocks_zip_slip(tmp_path: Path) -> None:
    with pytest.raises(PathSecurityError):
        validate_zip_member(tmp_path, "../../evil.sh")
