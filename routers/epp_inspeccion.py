from io import BytesIO

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from functions.epp_inspeccion_service import desde_sharepoint, generar_pdf_inspeccion_epp
from models.epp_inspeccion import InspeccionEppRequest, InspeccionEppSharePoint

router = APIRouter(prefix="/api/v1", tags=["inspeccion-epp"])


@router.post("/generar-pdf-inspeccion-epp/")
def generar_pdf_inspeccion_epp_endpoint(payload: InspeccionEppRequest):
    """FOR SEI 001 - Inspección para el cambio de EPP's y ropa de trabajo (A4 horizontal)."""
    if not payload.colaboradores:
        raise HTTPException(status_code=422, detail="La inspección no tiene colaboradores.")
    try:
        pdf_bytes = generar_pdf_inspeccion_epp(payload)
        file_stream = BytesIO(pdf_bytes)
        file_stream.seek(0)
        return StreamingResponse(
            file_stream,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{payload.codigo}.pdf"'},
        )
    except Exception as e:
        print(f"Error generando PDF de inspección EPP: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generar-pdf-inspeccion-epp-sharepoint/")
def generar_pdf_inspeccion_epp_sharepoint_endpoint(payload: InspeccionEppSharePoint):
    """Mismo PDF, pero recibe los ítems de SharePoint tal cual (lo usa el flujo EPP_FORSEI001_PDF)."""
    return generar_pdf_inspeccion_epp_endpoint(desde_sharepoint(payload))
