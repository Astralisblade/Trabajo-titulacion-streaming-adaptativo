# Anexo I · Datos y procesamiento experimental

**Kevin Junior Chocho Quizhpi · ESPOCH · Tecnologías de la Información**

Este anexo reúne los registros de reproducción de video en vivo mediante MPEG-DASH, las mediciones de red y el procesamiento estadístico de 40 sesiones. El cálculo de la puntuación MOS O.46 y la documentación de su implementación se presentan por separado en el Anexo J.

## Consulta de resultados

| Evidencia | Contenido | Uso en la tesis |
|---|---|---|
| [Índice de registros](registros-experimentales/README.md) | Un JSON de dash.js por sesión, con enlace a cada archivo | Anexo I y trazabilidad de las mediciones |
| [Mediciones de red](registros-experimentales/red.zip) | 40 informes de iperf3 y 40 archivos de ping por escenario y repetición | Contraste de las condiciones de red |
| [Datos por sesión](resultados-experimentales/sesiones.csv) | 40 filas con rutas a las fuentes, métricas y tiempos | Dispersión del bitrate y del retardo de inicio |
| [Estadísticos](resultados-experimentales/resumen.csv) | Medias, desviaciones e intervalos de confianza | Tablas 4-1 a 4-4 y comparación de las métricas por escenario |
| [Evolución temporal](resultados-experimentales/evolucion.csv) | Media del campo de bitrate por segundo y número de muestras disponibles | Gráfica de evolución temporal |
| [Procesamiento](procesamiento-qoe/README.md) | Filtros y cálculo por escenario | Metodología, apartados 3.10 y 4.2 |

## 1. Diseño experimental

Un servidor y un cliente se conectaron en una LAN punto a punto. El servidor publicó la señal de una cámara mediante MPEG-DASH y Nginx. El cliente registró la reproducción con dash.js. En la salida del servidor se configuraron con Traffic Control un retardo añadido de 400 ms y una pérdida de paquetes del 0,1 %. Se cambió el límite de ancho de banda entre escenarios. Cada sesión tuvo una duración nominal de cinco minutos.

| Escenario | Límite (kbps) | Sesiones | Muestras de dash.js |
|---|---:|---:|---:|
| E1 | 2600 | 10 | 3023 |
| E2 | 1400 | 10 | 3022 |
| E3 | 800 | 10 | 3023 |
| E4 | 500 | 10 | 3040 |
| **Total** | | **40** | **12 108** |

Se mantiene la grafía original de las carpetas, por ejemplo `Esenario_1/P1` y `Esenario_2/E2P1`. La pareja escenario y repetición identifica cada sesión. El total de muestras incluye valores nulos de bitrate. Los 40 JSON de dash.js se conservan íntegros. En las copias de iperf3 se omitieron los campos de identificación del equipo `start.system_info` y `start.cookie`. Los registros conservan direcciones privadas de la LAN y marcas de tiempo.

## 2. Reproducir el análisis

Descargue una versión completa del repositorio y descomprímala. Abra una terminal en la carpeta que contiene este README y las tres carpetas del anexo. Se necesita Python 3.9 o posterior. El procesamiento usa la biblioteca estándar. Mantenga red.zip comprimido.

```bash
python procesamiento-qoe/generar_resultados.py
```

En Windows también puede utilizar `py` en lugar de `python`. El programa verifica las sumas SHA-256 de los JSON de dash.js, lee los informes de iperf3 y vuelve a escribir los tres CSV de resultados. Para comparar con la versión publicada, ejecute el programa sobre una copia. El mensaje esperado es **40 sesiones; 12108 muestras.** En Excel importe los CSV como UTF-8, con punto y coma como separador de columnas y coma decimal.

Para consultar únicamente E1 en la terminal:

```bash
python procesamiento-qoe/procesar_qoe.py registros-experimentales/Esenario_1
```

## 3. Comprobar una cifra

En sesiones.csv filtre E1 y compruebe que figuren las repeticiones 1 a 10. Promedie los diez valores de retardo_inicio_s. El resultado es 3,041 s. En resumen.csv busque E1 y ese indicador. La misma media corresponde al retardo de inicio de la Tabla 4-1. Para rastrear un dato individual, abra la ruta de archivo_qoe dentro de registros-experimentales. La ruta de archivo_red se encuentra dentro de red.zip.

## 4. Criterios de cálculo

- **Retardo de inicio**. Valor de retardo_de_inicio_s en cada JSON, en segundos.
- **Bitrate**. Se excluyen los valores nulos de bitrate_promedio_kbps y se redondea la media de cada sesión a cuatro decimales. El campo podría ser acumulativo. Esta operación reproduce el procesamiento empleado y no permite identificar el bitrate individual de los segmentos.
- **Cambios de calidad**. El último valor de tasa_de_cambios_de_calidad corresponde al recuento por sesión. Para la estabilidad se toma el último valor de estabilidad_del_flujo_cambios_por_min, expresado en cambios por minuto.
- **Evolución**. Se agrupan las muestras válidas por escenario y t_s. Cada segundo se promedia con los datos disponibles, sin rellenar los ausentes.
- **Red**. Se divide end.sum.bits_per_second de iperf3 entre 1000. El ping se conserva como evidencia adicional y no interviene en las medias de QoE.
- **Resumen**. Las diez sesiones tienen igual peso. Para cada indicador se calcula la media, la desviación estándar muestral s con divisor 9 y el intervalo bilateral de confianza del 95 % para la media mediante t de Student, con 9 grados de libertad. El margen es 2,262157 × s / √10. Los intervalos son cálculos complementarios de este anexo y presuponen independencia entre sesiones. Los CSV presentan hasta seis decimales.

## 5. Alcance y limitaciones de la verificación

Las 40 mediciones iperf3 registran UDP, reverse=0 y 320 s de duración configurada. Según las marcas de tiempo, dash.js inició cada sesión entre 3,7 y 10,0 s después del inicio de iperf3. Los dos registros se solapan. El cliente de iperf3 transmitió hacia el servidor, en sentido opuesto a la entrega del video. Por tanto, la tasa de iperf3 por sí sola no verifica el límite de salida del servidor ni la capacidad de descarga del reproductor. La columna inicio_sesion_menos_inicio_iperf_s se calcula con meta.started_at_iso y start.timestamp.timesecs, de precisión entera en el informe de red.

Este paquete reproduce el análisis de los archivos conservados. Para repetir la captura se requiere verificar la versión del reproductor que exportó samples, pues la copia del prototipo revisada exporta un resumen diferente. El conjunto disponible no documenta por intervalo la resolución, la frecuencia de cuadros ni las interrupciones. El alcance se limita a un cliente.
