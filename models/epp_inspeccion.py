"""Modelos del formato FOR SEI 001 - Inspección para el cambio de EPP's y ropa de trabajo."""
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class EppColumna(BaseModel):
    """Una columna EPP del formato (snapshot del catálogo al momento de guardar)."""
    model_config = ConfigDict(extra="ignore")
    id: Optional[int] = None
    codigo: str
    detalle: Optional[str] = ""
    orden: Optional[float] = None
    foto: Optional[str] = None          # base64 puro o data URI (image/png, image/jpeg)


class ColaboradorInsp(BaseModel):
    model_config = ConfigDict(extra="ignore")
    num: int
    codigo: Optional[str] = ""
    cedula: Optional[str] = ""
    nombre: str
    cargo: Optional[str] = ""
    observaciones: Optional[str] = ""
    firma: Optional[str] = None         # data URI que entrega el PenInput de Power Apps


class CantidadInsp(BaseModel):
    model_config = ConfigDict(extra="ignore")
    num: int                            # N° del colaborador dentro de la inspección
    codigo_epp: str
    cantidad: float


class FirmaCierre(BaseModel):
    model_config = ConfigDict(extra="ignore")
    nombre: Optional[str] = ""
    fecha: Optional[str] = ""
    firma: Optional[str] = None


class InspeccionEppRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    codigo: str                         # Title de EPP_INSPECCION (FOR-SEI-001-000123)
    area: Optional[str] = ""
    empresa: Optional[str] = ""
    proyecto: Optional[str] = ""
    lugar: Optional[str] = ""
    dimension: Optional[str] = ""
    actividad: Optional[str] = ""
    c_costos: Optional[str] = ""
    c_gastos: Optional[str] = ""
    fecha: Optional[str] = ""           # yyyy-mm-dd o ISO; se muestra dd/mm/yyyy
    responsable: Optional[str] = ""
    supervisor: Optional[str] = ""
    epps: List[EppColumna] = Field(default_factory=list)
    colaboradores: List[ColaboradorInsp] = Field(default_factory=list)
    cantidades: List[CantidadInsp] = Field(default_factory=list)
    firma_area: Optional[FirmaCierre] = None
    firma_seguridad: Optional[FirmaCierre] = None
    firma_subcontratista: Optional[FirmaCierre] = None


class InspeccionEppSharePoint(BaseModel):
    """Payload "crudo" que arma Power Automate con 1 sola expresión:
    los ítems tal como los devuelve SharePoint (Obtener elemento / Obtener elementos).
    La traducción a InspeccionEppRequest se hace en epp_inspeccion_service.desde_sharepoint()."""
    model_config = ConfigDict(extra="ignore")

    cabecera: Dict[str, Any] = Field(default_factory=dict)          # ítem de EPP_INSPECCION
    colaboradores: List[Dict[str, Any]] = Field(default_factory=list)  # value de EPP_INSPECCION_COL
    cantidades: List[Dict[str, Any]] = Field(default_factory=list)     # value de EPP_INSPECCION_CANT
    epps: List[EppColumna] = Field(default_factory=list)              # armado en el bucle del flujo
