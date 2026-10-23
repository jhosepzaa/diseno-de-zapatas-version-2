"""Rutas aditivas de productividad; propuestas de cargas y manuales permitidos."""
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from engine.domain.load_cases import LoadCaseKind
from engine.domain.load_cases import CombinationDefinition
from engine.domain.load_templates import (
    CaseIdentity, LoadTemplate, REVIEW_NOTE, STANDARD_SET_E060_E030, STANDARD_SET_NOTE,
    TemplateBindingError, TemplatePreview, preview, standard_combination_set, templates,
)

router = APIRouter(prefix="/api", tags=["Productividad"])


class TemplateCatalog(BaseModel):
    schema_version: Literal["1"] = "1"
    code: str = "E.060 designada por el proyecto: propuesta 2019"
    source_path: str = "docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf"
    source_pages: list[int] = Field(default_factory=lambda: [54, 55])
    templates: list[LoadTemplate]
    factors_unit: Literal["dimensionless"] = "dimensionless"
    requires_confirmation: bool = True
    complete_design_set: bool = False
    note: str = REVIEW_NOTE


class TemplatePreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template_id: str
    cases: list[CaseIdentity] = Field(min_length=1, max_length=128)
    bindings: dict[LoadCaseKind, list[str]]
    name_prefix: str = Field(min_length=1, max_length=120)


@router.get("/load-templates", response_model=TemplateCatalog)
def load_templates():
    return TemplateCatalog(templates=templates())


@router.post("/load-templates/preview", response_model=TemplatePreview)
def preview_load_template(request: TemplatePreviewRequest):
    try:
        return preview(request.template_id, request.cases, request.bindings, request.name_prefix)
    except TemplateBindingError as error:
        raise HTTPException(422, detail=[{
            "loc": ["body", *error.field.split(".")],
            "msg": str(error), "type": "template_binding",
        }]) from error


class StandardSetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cases: list[CaseIdentity] = Field(min_length=1, max_length=128)


class StandardSetResponse(BaseModel):
    combination_set: Literal["E060_E030"] = STANDARD_SET_E060_E030
    definitions: list[CombinationDefinition]
    note: str = STANDARD_SET_NOTE


@router.post("/load-combinations/standard", response_model=StandardSetResponse)
def standard_load_combinations(request: StandardSetRequest):
    """Las combinaciones que formará el programa con estos casos (2026-10-23).

    Es la MISMA función que expande `combination_set` en las peticiones de diseño: la
    interfaz las muestra para que el proyectista vea qué se va a calcular, sin formarlas."""
    try:
        return StandardSetResponse(definitions=standard_combination_set(request.cases))
    except TemplateBindingError as error:
        raise HTTPException(422, detail=[{
            "loc": ["body", *error.field.split(".")],
            "msg": str(error), "type": "template_binding",
        }]) from error


_DOCS = Path(__file__).resolve().parents[1] / "docs"
DocumentId = Literal["manual", "manual-pdf", "guia", "guia-pdf"]
_DOCUMENTS = {
    "manual": ("Manual de usuario", "manual_usuario.html", "text/html"),
    "manual-pdf": ("Manual de usuario (PDF)", "Manual de uso - Zapatas E060.pdf", "application/pdf"),
    "guia": ("Guía de uso", "guia_de_uso.html", "text/html"),
    "guia-pdf": ("Guía de uso (PDF)", "Guia de uso - Zapatas E060.pdf", "application/pdf"),
}


class DocumentationItem(BaseModel):
    id: DocumentId
    title: str
    media_type: str
    url: str
    available: bool


class DocumentationCatalog(BaseModel):
    documents: list[DocumentationItem]
    note: str = "Documentos del repositorio; contienen registros históricos. Consulte el estado del proyecto y las decisiones aplicables."


@router.get("/documentation", response_model=DocumentationCatalog)
def documentation():
    return DocumentationCatalog(documents=[
        DocumentationItem(id=key, title=title, media_type=media,
                          url=f"/api/documentation/{key}", available=(_DOCS / filename).is_file())
        for key, (title, filename, media) in _DOCUMENTS.items()
    ])


@router.get("/documentation/{document_id}")
def documentation_file(document_id: DocumentId):
    title, filename, media = _DOCUMENTS[document_id]
    path = _DOCS / filename
    if not path.is_file():
        raise HTTPException(404, f"Documento no disponible: {title}.")
    # Lista fija: la petición nunca proporciona una ruta del sistema de archivos.
    return FileResponse(path, media_type=media, filename=filename, content_disposition_type="inline")
