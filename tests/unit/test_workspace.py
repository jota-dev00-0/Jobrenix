from pathlib import Path

import pytest

from core.workspace import enforce_workspace_path, resolve_workspace


def test_resolve_workspace_creates_dirs(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    assert ws.root.exists()
    assert ws.uploads_dir.exists()
    assert ws.exports_dir.exists()
    assert ws.data_dir.exists()
    assert ws.logs_dir.exists()


def test_enforce_workspace_path_allows_child(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    target = enforce_workspace_path(ws, "uploads/resume.pdf")
    assert target == ws.uploads_dir / "resume.pdf"


def test_enforce_workspace_path_blocks_traversal(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    with pytest.raises(ValueError):
        enforce_workspace_path(ws, "../outside.txt")


def test_enforce_workspace_path_blocks_absolute_outside(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    outside = tmp_path / "outside.txt"
    outside.write_text("x")
    with pytest.raises(ValueError):
        enforce_workspace_path(ws, outside)


def test_enforce_workspace_path_blocks_symlink_escape(tmp_path: Path) -> None:
    ws = resolve_workspace(tmp_path / "ws")
    outside = tmp_path / "outside"
    outside.mkdir()
    link = ws.root / "link"
    link.symlink_to(outside)
    with pytest.raises(ValueError):
        enforce_workspace_path(ws, link / "secret.txt")
