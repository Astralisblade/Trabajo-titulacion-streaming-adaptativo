# Cálculo de la puntuación MOS O.46

## Entorno y ejecución

Python 3, NumPy, openpyxl e itu-p1203. Se identificó la versión 1.11.0 de itu-p1203 en el equipo consultado. No se ha confirmado la versión empleada en la ejecución original. Las versiones históricas de NumPy y openpyxl no se registraron.

1. Consulte la licencia y las instrucciones del [proyecto itu-p1203](https://github.com/itu-p1203/itu-p1203). La implementación se obtiene por separado. Use un entorno de investigación autorizado con la versión indicada y sus dependencias.
2. Ejecute `python -m pip install openpyxl numpy` si faltan estas dependencias. Compruebe el entorno con `python -m pip show itu-p1203 numpy openpyxl`.
3. Desde la raíz del repositorio ejecute `python calculo-mos/exportar_tabla_mos.py`. Se requieren las cuatro carpetas Esenario_1 a Esenario_4 en datos-y-procesamiento/registros-experimentales, con una carpeta por repetición y un archivo metrics_*.json en cada una.
4. Abra calculo-mos/tabla_mos.xlsx en Excel para calcular las fórmulas. Una nueva ejecución sobrescribe este archivo. Cada columna corresponde a un escenario. Las filas 2 a 11 contienen las repeticiones 1 a 10 y las filas 12 y 13, la media y la desviación estándar muestral de los valores redondeados a cuatro decimales.

## Datos enviados a P1203Standalone

El script conserva el procedimiento original de estimación en modo 0. Descarta los valores nulos de bitrate_promedio_kbps y asigna a cada muestra restante un segundo consecutivo a partir de cero. No utiliza las marcas t_s para reconstruir la línea temporal.

| Campo | Contenido enviado |
|---|---|
| I11 | Audio AAC-LC, 128 kbps, 48 kHz y dos canales. |
| I13 | H.264, bitrate_promedio_kbps por muestra, 1280 × 720 y 25 fps fijos. |
| I14 | initial_loading_delay con retardo_de_inicio_s y stalling_events vacío. |
| I23 | Omitido. |
| IGen | device=pc, display_size=24, viewing_distance=1.5. |

La salida solicitada es O46. La presencia de I14 en el diccionario no demuestra que la biblioteca haya aplicado el retardo. No hay historial de interrupciones ni confirmación del bitrate individual, resolución o fps efectivos de cada segmento. El resultado es una estimación bajo esos supuestos, pendiente de validación técnica.

## Adaptaciones para reproducir el procesamiento

Se reemplazó la ruta local por una relativa, se habilitaron los avisos y se ordenaron las carpetas por número de repetición para evitar situar P10 antes de P2. Se comprueba que existan diez archivos y diez resultados por escenario. Se conservó la función de cálculo original. Para contrastar sesiones con exportaciones previas, use el identificador de carpeta, pues el orden original era alfabético.

## Referencias de la implementación

- [Repositorio de itu-p1203 y condiciones de uso](https://github.com/itu-p1203/itu-p1203)
- Raake et al. (2017). [A bitstream-based, scalable video-quality model for HTTP adaptive streaming: ITU-T P.1203.1](https://doi.org/10.1109/QoMEX.2017.7965631).
- Robitza et al. (2018). HTTP Adaptive Streaming QoE Estimation with ITU-T Rec. P.1203 – Open Databases and Software. ACM MMSys.
