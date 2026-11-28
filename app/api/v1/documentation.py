"""Read-only API endpoint serving verified RAMPART documentation files for the in-app docs page."""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.auth.dependencies import require_developer
from app.auth.models import AdminUser

router = APIRouter(prefix="/documentation", tags=["Documentation"])

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_SCREENSHOTS_DIR = (_REPO_ROOT / "docs" / "screenshots").resolve()
_ALLOWED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


class DocEntry(BaseModel):
    doc_id: str
    title: str
    description: str
    path: str


class DocContentResponse(DocEntry):
    content: str


# Explicit allowlist of RAMPART's own documentation files (never arbitrary paths)
_ALLOWED_DOCS: List[DocEntry] = [
    DocEntry(
        doc_id="overview",
        title="Overview",
        description="Project introduction, capabilities, architecture, and quick start.",
        path="README.md",
    ),
    DocEntry(
        doc_id="user-guide",
        title="User Guide",
        description="How operators use Command Center, Rollouts, Gate, Guard, Chronicle, and Settings.",
        path="docs/user-guide.md",
    ),
    DocEntry(
        doc_id="demo-mode",
        title="Demo Mode Guide",
        description="Entering Demo Mode, the 7 scenarios, walkthroughs, and isolation guarantees.",
        path="docs/demo-mode.md",
    ),
    DocEntry(
        doc_id="architecture",
        title="Architecture",
        description="Backend, frontend, database, Flagsmith/Prometheus, and Demo Mode isolation.",
        path="docs/architecture.md",
    ),
    DocEntry(
        doc_id="getting-started",
        title="Getting Started",
        description="Prerequisites, installation, migrations, environment variables, and tests.",
        path="docs/getting-started.md",
    ),
    DocEntry(
        doc_id="judge-walkthrough",
        title="Judge Walkthrough",
        description="5–8 minute presentation guide, scenario scripts, and technical Q&A.",
        path="JUDGE_WALKTHROUGH.md",
    ),
    DocEntry(
        doc_id="agent-skill",
        title="Agent Skill Guide",
        description="Companion flagsmith-safe-release Agent Skill architecture, workflow, and safety.",
        path="docs/agent-skill.md",
    ),
]

_ALLOWED_DOCS_BY_ID: Dict[str, DocEntry] = {d.doc_id: d for d in _ALLOWED_DOCS}


@router.get(
    "",
    response_model=List[DocEntry],
    summary="List available RAMPART documentation guides",
)
def list_documentation(
    _user: AdminUser = Depends(require_developer),
) -> List[DocEntry]:
    return _ALLOWED_DOCS


@router.get(
    "/assets/{asset_name}",
    summary="Serve a verified RAMPART documentation screenshot",
)
def get_documentation_asset(
    asset_name: str,
    _user: AdminUser = Depends(require_developer),
) -> FileResponse:
    safe_name = Path(asset_name).name
    if safe_name != asset_name or Path(safe_name).suffix.lower() not in _ALLOWED_IMAGE_EXTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid documentation asset name.",
        )

    target = (_SCREENSHOTS_DIR / safe_name).resolve()
    if target.parent != _SCREENSHOTS_DIR or not target.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Documentation asset '{safe_name}' not found.",
        )

    return FileResponse(target)


@router.get(
    "/{doc_id}",
    response_model=DocContentResponse,
    summary="Retrieve a specific RAMPART documentation guide",
)
def get_documentation(
    doc_id: str,
    _user: AdminUser = Depends(require_developer),
) -> DocContentResponse:
    entry = _ALLOWED_DOCS_BY_ID.get(doc_id)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Documentation guide '{doc_id}' not found.",
        )

    file_path = (_REPO_ROOT / entry.path).resolve()
    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Documentation file '{entry.path}' is not available on disk.",
        )

    content = file_path.read_text(encoding="utf-8")
    return DocContentResponse(**entry.model_dump(), content=content)
