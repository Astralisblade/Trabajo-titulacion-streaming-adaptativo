"""
Procesamiento de metricas QoE para un escenario de streaming MPEG-DASH.
Uso: python procesar_qoe.py <carpeta_escenario>

Los archivos JSON pueden estar directamente en la carpeta
o dentro de subcarpetas (pr1, pr2, E2P1, etc.)
"""

import json
import sys
import os
import statistics
from glob import glob


def leer_qoe(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    retardo = d["retardo_de_inicio_s"]
    bitrates = [s["bitrate_promedio_kbps"] for s in d["samples"]
                if s["bitrate_promedio_kbps"] is not None]
    bitrate_promedio = round(statistics.mean(bitrates), 4) if bitrates else None
    tasa_cambios = d["samples"][-1]["tasa_de_cambios_de_calidad"]
    estabilidad  = d["samples"][-1]["estabilidad_del_flujo_cambios_por_min"]
    return {
        "retardo_inicio_s":            retardo,
        "bitrate_promedio_kbps":       bitrate_promedio,
        "tasa_cambios_calidad":        tasa_cambios,
        "estabilidad_cambios_por_min": estabilidad,
    }


def es_qoe(path):
    """Verifica que el JSON tenga la clave retardo_de_inicio_s (es archivo QoE)."""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return "retardo_de_inicio_s" in d
    except Exception:
        return False


def procesar_escenario(carpeta):
    # Busca archivos con y sin extension .json, en la carpeta y subcarpetas
    todos = glob(os.path.join(carpeta, "**", "*"), recursive=True)
    archivos = sorted([f for f in todos if os.path.isfile(f) and es_qoe(f)])

    if not archivos:
        print("No se encontraron archivos QoE en la carpeta indicada.")
        sys.exit(1)

    resultados = []
    for path in archivos:
        rep  = os.path.basename(path)
        datos = leer_qoe(path)
        resultados.append((rep, datos))

    metricas = {
        "retardo_inicio_s":            "Retardo de inicio (s)",
        "bitrate_promedio_kbps":       "Bitrate promedio (kbps)",
        "tasa_cambios_calidad":        "Tasa de cambios de calidad",
        "estabilidad_cambios_por_min": "Estabilidad (cambios/min)",
    }

    escenario = os.path.basename(carpeta)
    sep = "-" * 60

    print("")
    print(sep)
    print(f"  Escenario: {escenario}   |   N = {len(resultados)} repeticiones")
    print(sep)
    print(f"  {'Metrica':<34} {'Media +/- Desv. Est.':>22}")
    print(sep)

    for key, nombre in metricas.items():
        valores = [r[key] for _, r in resultados if r[key] is not None]
        media = round(statistics.mean(valores), 4)
        desv  = round(statistics.stdev(valores), 4) if len(valores) > 1 else 0.0
        celda = f"{media} +/- {desv}"
        print(f"  {nombre:<34} {celda:>22}")

    print(sep)
    print("")


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        carpeta = sys.argv[1]
    else:
        sys.exit("Uso: python procesar_qoe.py <carpeta_escenario>")
    if not os.path.isdir(carpeta):
        print(f"Error: '{carpeta}' no es una carpeta valida.")
        sys.exit(1)
    procesar_escenario(carpeta)
