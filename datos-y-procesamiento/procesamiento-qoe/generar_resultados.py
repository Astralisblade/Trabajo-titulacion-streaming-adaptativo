"""Reproduce los CSV del Anexo I con Python 3.9 o posterior."""
from pathlib import Path
from datetime import datetime
from statistics import mean, stdev
import csv, hashlib, json, math, zipfile
from procesar_qoe import leer_qoe

base = Path(__file__).resolve().parents[1]
datos = base / 'registros-experimentales'
salida = base / 'resultados-experimentales'
salida.mkdir(exist_ok=True)
def guardar(nombre, filas):
    with (salida / nombre).open('w', encoding='utf-8-sig', newline='') as f:
        tabla = csv.DictWriter(f, fieldnames=list(filas[0]), delimiter=';')
        tabla.writeheader()
        for fila in filas:
            tabla.writerow({k: str(round(v, 6)).replace('.', ',') if isinstance(v, float) else v for k,v in fila.items()})

for linea in (datos/'SHA256SUMS.txt').read_text().splitlines():
    sha, nombre = linea.split('  ', 1)
    if hashlib.sha256((datos/nombre).read_bytes()).hexdigest() != sha:
        raise ValueError('Registro modificado: '+nombre)
sesiones, resumen, tiempos = [], [], []
with zipfile.ZipFile(datos/'red.zip') as red:
    for i, bw in enumerate([2600,1400,800,500], 1):
        serie = {}
        for j in range(1,11):
            carpeta = f'Esenario_{i}/' + ('' if i==1 else f'E{i}') + f'P{j}'
            archivo, = (datos/carpeta).glob('metrics_*.json')
            d = json.loads(archivo.read_bytes())
            q = leer_qoe(archivo)
            nombre, = [n for n in red.namelist() if n.startswith(carpeta+'/resultado_')]
            r = json.loads(red.read(nombre))
            inicio = datetime.fromisoformat(d['meta']['started_at_iso'].replace('Z','+00:00')).timestamp()
            desfase = inicio - r['start']['timestamp']['timesecs']
            prueba = r['start']['test_start']
            total = r['end']['sum']
            validas = 0
            for s in d['samples']:
                b = s['bitrate_promedio_kbps']
                if b is not None:
                    serie.setdefault(s['t_s'],[]).append(b)
                    validas += 1
            sesiones.append(dict(escenario=f'E{i}', repeticion=j, limite_kbps=bw, muestras=len(d['samples']),
                muestras_bitrate_validas=validas, **q, iperf_kbps=total['bits_per_second']/1000,
                protocolo=prueba['protocol'], reverse=prueba['reverse'], duracion_iperf_s=total['seconds'],
                inicio_sesion_menos_inicio_iperf_s=desfase, archivo_qoe=archivo.relative_to(datos).as_posix(), archivo_red=nombre))
        for t, valores in sorted(serie.items()):
            tiempos.append(dict(escenario=f'E{i}', segundo=t, muestras=len(valores), media_bitrate_kbps=mean(valores)))
        for k in [*q, 'iperf_kbps']:
            v=[fila[k] for fila in sesiones[-10:] if fila[k] is not None]
            if len(v)!=10: raise ValueError(f'E{i}: faltan valores para {k}')
            m, sd = mean(v), stdev(v)
            margen = 2.2621571628540993 * sd / math.sqrt(10)
            resumen.append(dict(escenario=f'E{i}', limite_kbps=bw, indicador=k, n=len(v), media=m,
                desviacion_muestral=sd, margen_95=margen, ic95_inferior=m-margen, ic95_superior=m+margen))
guardar('sesiones.csv', sesiones)
guardar('resumen.csv', resumen)
guardar('evolucion.csv', tiempos)
print(len(sesiones), 'sesiones;', sum(x['muestras'] for x in sesiones), 'muestras.')
