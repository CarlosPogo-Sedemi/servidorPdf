"""Generación del PDF FOR SEI 001 con HTML (Jinja2) + WeasyPrint.

- Pagina columnas EPP (EPP_COLS_POR_HOJA) y filas de colaboradores (FILAS_POR_HOJA):
  hojas = bloques_de_epp x bloques_de_colaboradores, igual que el formato físico.
- Las fotos y firmas llegan en base64; se reducen con Pillow para que el PDF pese poco.
"""
import base64
import binascii
import io
import math
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image
from weasyprint import HTML

from models.epp_inspeccion import InspeccionEppRequest, InspeccionEppSharePoint

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates_html"
STATIC_DIR = BASE_DIR / "assets" / "epp"

EPP_COLS_POR_HOJA = 12      # el Excel trae 14; con 12 la foto y la descripción se leen en A4
FILAS_POR_HOJA = 20         # igual que el formato físico

_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


# ---------------------------------------------------------------- utilidades
def _b64_a_bytes(valor: Optional[str]) -> Optional[bytes]:
    """Acepta data URI, base64 puro o el JSON entre comillas que devuelve Power Apps."""
    if not valor:
        return None
    v = valor.strip().strip('"')
    if v.startswith("data:"):
        v = v.split(",", 1)[-1]
    v = v.replace("\n", "").replace("\r", "").replace(" ", "")
    v += "=" * (-len(v) % 4)
    try:
        return base64.b64decode(v)
    except (binascii.Error, ValueError):
        return None


def _imagen_data_uri(valor: Optional[str], max_px: int, fondo_blanco: bool) -> Optional[str]:
    """Reduce la imagen y la devuelve como data URI listo para <img src>."""
    datos = _b64_a_bytes(valor)
    if not datos:
        return None
    try:
        img = Image.open(io.BytesIO(datos))
        img.load()
    except Exception:
        return None

    img.thumbnail((max_px, max_px))
    salida = io.BytesIO()
    if fondo_blanco:
        # fotos: JPEG con fondo blanco (más liviano)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            base = Image.new("RGB", img.size, (255, 255, 255))
            base.paste(img, mask=img.split()[-1])
            img = base
        else:
            img = img.convert("RGB")
        img.save(salida, format="JPEG", quality=80)
        mime = "image/jpeg"
    else:
        # firmas: PNG con transparencia
        img.save(salida, format="PNG")
        mime = "image/png"
    return f"data:{mime};base64,{base64.b64encode(salida.getvalue()).decode()}"


def _archivo_data_uri(nombre: str) -> Optional[str]:
    ruta = STATIC_DIR / nombre
    if not ruta.exists():
        return None
    mime = "image/png" if ruta.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(ruta.read_bytes()).decode()}"


def _fecha(valor: Optional[str]) -> str:
    if not valor:
        return ""
    texto = valor.strip()
    try:
        # SharePoint entrega "2026-12-14" o "2026-12-14T05:00:00Z"
        return datetime.fromisoformat(texto.replace("Z", "+00:00")).strftime("%d/%m/%Y")
    except ValueError:
        pass
    try:
        return datetime.strptime(texto, "%d/%m/%Y").strftime("%d/%m/%Y")
    except ValueError:
        return texto


def _num(valor: float) -> str:
    return str(int(valor)) if float(valor).is_integer() else f"{valor:g}"


def _bloques(lista: List, tam: int) -> List[List]:
    if not lista:
        return [[]]
    return [lista[i:i + tam] for i in range(0, len(lista), tam)]


# ---------------------------------------------------------------- armado
def _preparar(data: InspeccionEppRequest) -> Dict:
    epps = sorted(
        data.epps,
        key=lambda e: (e.orden if e.orden is not None else math.inf, e.codigo),
    )
    epps_vm = [
        {
            "codigo": e.codigo,
            "detalle": e.detalle or "",
            "foto": _imagen_data_uri(e.foto, 220, fondo_blanco=True),
        }
        for e in epps
    ]

    colaboradores = sorted(data.colaboradores, key=lambda c: c.num)
    cols_vm = [
        {
            "num": i + 1,                       # renumera 1..n aunque hayan borrado filas
            "num_origen": c.num,
            "codigo": c.codigo or "",
            "nombre": c.nombre,
            "cargo": c.cargo or "",
            "observaciones": c.observaciones or "",
            "firma": _imagen_data_uri(c.firma, 360, fondo_blanco=False),
        }
        for i, c in enumerate(colaboradores)
    ]

    # matriz cantidades[(num_origen, codigo_epp)] -> suma
    cant: Dict[Tuple[int, str], float] = {}
    for q in data.cantidades:
        clave = (q.num, q.codigo_epp)
        cant[clave] = cant.get(clave, 0) + (q.cantidad or 0)

    total_por_epp: Dict[str, float] = {}
    for (_, cod), valor in cant.items():
        total_por_epp[cod] = total_por_epp.get(cod, 0) + valor

    bloques_epp = _bloques(epps_vm, EPP_COLS_POR_HOJA)
    bloques_col = _bloques(cols_vm, FILAS_POR_HOJA)
    total_hojas = len(bloques_epp) * len(bloques_col)

    hojas = []
    n = 0
    for bc_idx, bloque_col in enumerate(bloques_col):
        ultima_fila = bc_idx == len(bloques_col) - 1
        for bloque_epp in bloques_epp:
            n += 1
            filas = []
            for c in bloque_col:
                celdas = []
                for e in bloque_epp:
                    v = cant.get((c["num_origen"], e["codigo"]))
                    celdas.append(_num(v) if v else "/")
                filas.append({**c, "celdas": celdas})
            # filas vacías hasta completar el bloque (se cierran con diagonal)
            vacias = FILAS_POR_HOJA - len(filas)

            if ultima_fila:
                etiqueta_total = "CANTIDAD TOTAL"
                totales = [_num(total_por_epp[e["codigo"]]) if total_por_epp.get(e["codigo"]) else "/" for e in bloque_epp]
            else:
                etiqueta_total = "SUBTOTAL HOJA"
                totales = []
                for e in bloque_epp:
                    s = sum(cant.get((c["num_origen"], e["codigo"]), 0) for c in bloque_col)
                    totales.append(_num(s) if s else "/")

            hojas.append({
                "numero": n,
                "epps": bloque_epp,
                "epp_vacias": EPP_COLS_POR_HOJA - len(bloque_epp),
                "filas": filas,
                "filas_vacias": vacias,
                "num_inicio": (bloque_col[0]["num"] if bloque_col else 1),
                "etiqueta_total": etiqueta_total,
                "totales": totales,
                "es_ultima": n == total_hojas,
            })

    def firma(f):
        if not f:
            return {"nombre": "", "fecha": "", "firma": None}
        return {
            "nombre": f.nombre or "",
            "fecha": _fecha(f.fecha),
            "firma": _imagen_data_uri(f.firma, 360, fondo_blanco=False),
        }

    return {
        "cab": {
            "codigo": data.codigo,
            "area": data.area or "",
            "empresa": data.empresa or "",
            "proyecto": data.proyecto or "",
            "lugar": data.lugar or "",
            "dimension": data.dimension or "",
            "actividad": data.actividad or "",
            "c_costos": data.c_costos or "",
            "c_gastos": data.c_gastos or "",
            "fecha": _fecha(data.fecha),
            "responsable": data.responsable or "",
            "supervisor": data.supervisor or "",
        },
        "hojas": hojas,
        "total_hojas": total_hojas,
        "epp_cols": EPP_COLS_POR_HOJA,
        "firmas": [
            {"titulo": "RESPONSABLE DEL ÁREA O PROYECTO", **firma(data.firma_area)},
            {"titulo": "SEGURIDAD INDUSTRIAL", **firma(data.firma_seguridad)},
            {"titulo": "RESPONSABLE DEL SUBCONTRATISTA", **firma(data.firma_subcontratista)},
        ],
        "logo_sedemi": _archivo_data_uri("logo_sedemi.png"),
        "logo_sig": _archivo_data_uri("logo_sig.jpeg"),
    }


def generar_pdf_inspeccion_epp(data: InspeccionEppRequest) -> bytes:
    contexto = _preparar(data)
    html = _env.get_template("inspeccion_epp.html").render(**contexto)
    return HTML(string=html, base_url=str(BASE_DIR)).write_pdf()


# ---------------------------------------------------------------- SharePoint -> modelo
def _txt(item: Dict, campo: str) -> str:
    valor = item.get(campo)
    if isinstance(valor, dict):          # columnas de elección/persona llegan como {"Value": ...}
        valor = valor.get("Value")
    return "" if valor is None else str(valor).strip()


def _num_sp(item: Dict, campo: str, defecto: float = 0) -> float:
    try:
        return float(item.get(campo))
    except (TypeError, ValueError):
        return defecto


def desde_sharepoint(sp: InspeccionEppSharePoint) -> InspeccionEppRequest:
    """Traduce los nombres internos de las listas EPP_INSPECCION / _COL / _CANT al modelo del PDF."""
    cab = sp.cabecera
    return InspeccionEppRequest(
        codigo=_txt(cab, "Title") or "FOR-SEI-001",
        area=_txt(cab, "Area"),
        empresa=_txt(cab, "Empresa"),
        proyecto=_txt(cab, "Proyecto"),
        lugar=_txt(cab, "Lugar"),
        dimension=_txt(cab, "Dimension"),
        actividad=_txt(cab, "Actividad"),
        c_costos=_txt(cab, "CCostos"),
        c_gastos=_txt(cab, "CGastos"),
        fecha=_txt(cab, "FechaInspeccion"),
        responsable=_txt(cab, "Responsable"),
        supervisor=_txt(cab, "Supervisor"),
        epps=sp.epps,
        colaboradores=[
            {
                "num": int(_num_sp(c, "Num")),
                "codigo": _txt(c, "CodColaborador"),
                "cedula": _txt(c, "Cedula"),
                "nombre": _txt(c, "NombreColaborador"),
                "cargo": _txt(c, "Cargo"),
                "observaciones": _txt(c, "Observaciones"),
            }
            for c in sp.colaboradores
        ],
        cantidades=[
            {
                "num": int(_num_sp(q, "Num")),
                "codigo_epp": _txt(q, "CodigoEPP"),
                "cantidad": _num_sp(q, "Cantidad"),
            }
            for q in sp.cantidades
            if _num_sp(q, "Cantidad") > 0
        ],
        firma_area={"nombre": _txt(cab, "NombreRespArea")},
        firma_seguridad={"nombre": _txt(cab, "NombreSeguridad")},
        firma_subcontratista={"nombre": _txt(cab, "NombreSubcontratista")},
    )
