"""System-prompt library endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..deps import get_prompts
from ..repository import SystemPromptRepository
from ..schemas import SystemPromptIn, SystemPromptOut

router = APIRouter(prefix="/prompts", tags=["prompts"])


@router.get("", response_model=list[SystemPromptOut])
def list_prompts(repo: SystemPromptRepository = Depends(get_prompts)):
    return repo.list()


@router.post("", response_model=SystemPromptOut, status_code=201)
def create_prompt(payload: SystemPromptIn, repo: SystemPromptRepository = Depends(get_prompts)):
    try:
        return repo.create(payload.name, payload.content)
    except Exception as exc:  # sqlite UNIQUE violation on name
        raise HTTPException(
            status_code=409, detail=f"Ya existe un prompt con ese nombre: {exc}"
        ) from None


@router.delete("/{prompt_id}", status_code=204)
def delete_prompt(prompt_id: int, repo: SystemPromptRepository = Depends(get_prompts)):
    if not repo.delete(prompt_id):
        raise HTTPException(status_code=404, detail="Prompt no encontrado")
