from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class WorkspaceContext:
    root: Path
    uploads_dir: Path
    exports_dir: Path
    data_dir: Path
    logs_dir: Path


def resolve_workspace(root: str | Path | None = None) -> WorkspaceContext:
    base = Path(root) if root is not None else Path(".workspace")
    resolved = base.expanduser().resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    uploads = resolved / "uploads"
    exports = resolved / "exports"
    data = resolved / "data"
    logs = resolved / "logs"
    for path in (uploads, exports, data, logs):
        path.mkdir(parents=True, exist_ok=True)
    return WorkspaceContext(
        root=resolved,
        uploads_dir=uploads,
        exports_dir=exports,
        data_dir=data,
        logs_dir=logs,
    )


def enforce_workspace_path(workspace: WorkspaceContext, candidate: str | Path) -> Path:
    path = Path(candidate)
    if not path.is_absolute():
        path = workspace.root / path
    resolved = path.resolve()
    root = workspace.root.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Path escapes workspace root: {candidate}") from exc
    return resolved
