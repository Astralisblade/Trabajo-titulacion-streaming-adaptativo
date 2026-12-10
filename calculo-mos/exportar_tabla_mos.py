import json
import os
import statistics
import logging
import re
from glob import glob
from itu_p1203 import P1203Standalone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Consulte el README antes de ejecutar.

# ── Configuración ──────────────────────────────────────────────────────────────
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos-y-procesamiento", "registros-experimentales")

ESCENARIOS = {
    "Esenario_1": "Escenario 1\n(2600 kbit/s)",
    "Esenario_2": "Escenario 2\n(1400 kbit/s)",
    "Esenario_3": "Escenario 3\n(800 kbit/s)",
    "Esenario_4": "Escenario 4\n(500 kbit/s)",
}

# ── Cálculo MOS ────────────────────────────────────────────────────────────────
def calcular_mos(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    samples = [s for s in d["samples"] if s["bitrate_promedio_kbps"] is not None]
    if not samples:
        return None
    input_dict = {
        "I11": {"segments": [{"index": i+1, "start": float(i), "bitrate": 128,
                               "duration": 1.0, "codec": "aaclc",
                               "sampling_frequency": 48000, "num_channels": 2}
                              for i in range(len(samples))]},
        "I13": {"segments": [{"index": i+1, "start": float(i),
                               "bitrate": s["bitrate_promedio_kbps"],
                               "duration": 1.0, "codec": "h264",
                               "resolution": "1280x720", "fps": 25}
                              for i, s in enumerate(samples)]},
        "I14": {"initial_loading_delay": d["retardo_de_inicio_s"], "stalling_events": []},
        "IGen": {"device": "pc", "display_size": 24, "viewing_distance": 1.5}
    }
    return P1203Standalone(input_dict).calculate_complete()["O46"]

# ── Recolección de datos ───────────────────────────────────────────────────────
resultados = {}
for esc, label in ESCENARIOS.items():
    archivos = sorted(glob(os.path.join(BASE, esc, "**", "metrics_*.json"), recursive=True))
    archivos.sort(key=lambda f: int(re.search(r"P(\d+)$", os.path.basename(os.path.dirname(f))).group(1)))
    if len(archivos) != 10:
        raise ValueError(f"{esc}: se esperaban diez archivos de métricas")
    vals = [v for v in [calcular_mos(f) for f in archivos] if v is not None]
    if len(vals) != 10: raise ValueError(f"{esc}: faltan resultados válidos")
    resultados[esc] = {"label": label, "vals": vals}
    print(f"{label.replace(chr(10), ' ')}: {len(vals)} repeticiones procesadas")

# ── Crear Excel ────────────────────────────────────────────────────────────────
wb = Workbook()
ws = wb.active
ws.title = "MOS O.46"

HEADER_FILL = PatternFill("solid", start_color="2E86AB", end_color="2E86AB")
STATS_FILL  = PatternFill("solid", start_color="D9E8F5", end_color="D9E8F5")
HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF", size=11)
NORMAL_FONT = Font(name="Arial", size=10)
BOLD_FONT   = Font(name="Arial", bold=True, size=10)
CENTER      = Alignment(horizontal="center", vertical="center", wrap_text=True)
thin        = Side(style="thin", color="AAAAAA")
BORDER      = Border(left=thin, right=thin, top=thin, bottom=thin)

def estilo(cell, font=None, fill=None):
    cell.font      = font or NORMAL_FONT
    cell.fill      = fill or PatternFill()
    cell.alignment = CENTER
    cell.border    = BORDER

# Encabezados
ws.cell(1, 1, "Repetición")
estilo(ws.cell(1, 1), font=HEADER_FONT, fill=HEADER_FILL)
for col, (esc, info) in enumerate(resultados.items(), start=2):
    estilo(ws.cell(1, col, info["label"]), font=HEADER_FONT, fill=HEADER_FILL)

# Repeticiones
for rep in range(10):
    row = rep + 2
    estilo(ws.cell(row, 1, f"Rep {rep+1}"), font=BOLD_FONT)
    for col, info in enumerate(resultados.values(), start=2):
        c = ws.cell(row, col, round(info["vals"][rep], 4))
        c.number_format = "0.0000"
        estilo(c)

# Media y Desv. Est. con fórmulas Excel
for fila, nombre in [(12, "Media"), (13, "Desv. Est.")]:
    estilo(ws.cell(fila, 1, nombre), font=BOLD_FONT, fill=STATS_FILL)
    for col in range(2, 6):
        letra = get_column_letter(col)
        formula = f"=AVERAGE({letra}2:{letra}11)" if nombre == "Media" else f"=STDEV({letra}2:{letra}11)"
        c = ws.cell(fila, col, formula)
        c.number_format = "0.0000"
        estilo(c, font=BOLD_FONT, fill=STATS_FILL)

# Dimensiones
ws.column_dimensions["A"].width = 14
for col in range(2, 6):
    ws.column_dimensions[get_column_letter(col)].width = 20
ws.row_dimensions[1].height = 40
for row in range(2, 14):
    ws.row_dimensions[row].height = 20

# Guardar
nombre = "tabla_mos.xlsx"
ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), nombre)
wb.save(ruta)
print(f"\nGuardada: {nombre}")
