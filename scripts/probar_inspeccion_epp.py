# Uso (desde la raiz del repo): python scripts/probar_inspeccion_epp.py . salida.pdf
import base64, io, sys, random
sys.path.insert(0, sys.argv[1])
from PIL import Image, ImageDraw
from models.epp_inspeccion import InspeccionEppRequest
from functions.epp_inspeccion_service import generar_pdf_inspeccion_epp

def img(color, w=300, h=300):
    im = Image.new("RGB", (w, h), color); d = ImageDraw.Draw(im)
    d.ellipse((40, 40, w-40, h-40), fill=(255,255,255)); d.rectangle((110,110,190,190), fill=color)
    b = io.BytesIO(); im.save(b, "JPEG"); return base64.b64encode(b.getvalue()).decode()
def firma():
    im = Image.new("RGBA", (500, 160), (0,0,0,0)); d = ImageDraw.Draw(im)
    pts = [(20+i*12, 80+random.randint(-50,50)) for i in range(38)]; d.line(pts, fill=(0,0,90,255), width=5)
    b = io.BytesIO(); im.save(b, "PNG"); return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

dets = ["CASCO DE SEGURIDAD BLANCO TIPO I","GAFAS CLARAS ANTIEMPAÑANTES","GUANTES DE NITRILO","BOTAS PUNTA DE ACERO","CAMISA JEAN MANGA LARGA","PANTALÓN JEAN","TAPONES AUDITIVOS","MASCARILLA N95","ARNÉS CUERPO COMPLETO","CHALECO REFLECTIVO","OVEROL IGNÍFUGO","PROTECTOR FACIAL","GUANTES DE CUERO","RESPIRADOR MEDIA CARA","IMPERMEABLE"]
epps = [{"id": i+1, "codigo": f"EPP-{100+i}", "detalle": d, "orden": i+1, "foto": img((random.randint(0,200),random.randint(0,200),random.randint(0,200)))} for i,d in enumerate(dets)]
nombres = ["JUAN PÉREZ LÓPEZ","MARÍA GÓMEZ RÍOS","CARLOS ANDRADE VERA","LUIS TORRES MENA","ANA CEVALLOS PAZ","PEDRO SALAZAR NIETO","JOSÉ QUISPE CHALCO","DIEGO MORA YÉPEZ"]
cols = [{"num": i+1, "codigo": str(1000+i), "nombre": n, "cargo": "SOLDADOR" if i%2 else "AYUDANTE DE MONTAJE", "observaciones": "Casco con fisura" if i==1 else "", "firma": firma()} for i,n in enumerate(nombres)]
cant = []
for c in cols:
    for e in random.sample(epps, 4): cant.append({"num": c["num"], "codigo_epp": e["codigo"], "cantidad": random.choice([1,1,2])})
req = InspeccionEppRequest(**{"codigo":"FOR-SEI-001-000045","area":"MONTAJE","empresa":"SEDEMI SCC","proyecto":"P-2026-118 · Galpón Industrial Norte","lugar":"Planta Quito","dimension":"OBRA","actividad":"Montaje estructura","c_costos":"CC-120","c_gastos":"CG-08","fecha":"2026-12-14T05:00:00Z","responsable":"Carlos Pogo","supervisor":"Ing. Ramírez",
  "epps":epps,"colaboradores":cols,"cantidades":cant,
  "firma_area":{"nombre":"Ing. Ramírez","firma":firma()},"firma_seguridad":{"nombre":"Tlgo. Vera","firma":firma()},"firma_subcontratista":None})
open(sys.argv[2], "wb").write(generar_pdf_inspeccion_epp(req)); print("ok")
