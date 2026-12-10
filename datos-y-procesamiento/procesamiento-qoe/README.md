# Procesamiento de métricas QoE

Desde la raíz del repositorio, con Python 3 y sin dependencias externas, ejecute un comando por escenario. Se conserva la grafía original de las carpetas.

```text
python procesamiento-qoe/procesar_qoe.py registros-experimentales/Esenario_1
python procesamiento-qoe/procesar_qoe.py registros-experimentales/Esenario_2
python procesamiento-qoe/procesar_qoe.py registros-experimentales/Esenario_3
python procesamiento-qoe/procesar_qoe.py registros-experimentales/Esenario_4
```

## Cálculo por sesión

El programa busca archivos con la clave retardo_de_inicio_s en las subcarpetas. Cada archivo de métricas representa una sesión.

| Indicador | Operación |
|---|---|
| Retardo de inicio (s) | Valor de retardo_de_inicio_s. |
| Bitrate (kbps) | Suma de valores no nulos de bitrate_promedio_kbps dividida por su cantidad, redondeada a cuatro decimales. Se excluye la sesión de esta métrica si no hay valores válidos. |
| Cambios por sesión | Último valor de tasa_de_cambios_de_calidad. |
| Cambios por minuto | Último valor de estabilidad_del_flujo_cambios_por_min. |

## Estadísticos por escenario

La consola muestra la media y la desviación estándar muestral de cada indicador, con igual peso por sesión válida. Para n valores, la media es Σxᵢ/n y la desviación estándar muestral es √[Σ(xᵢ − media)²/(n − 1)]. Los resultados corresponden a las tablas 4-1 a 4-4.

El cálculo reproduce la media de los valores registrados. La naturaleza acumulada o instantánea del campo de bitrate sigue sin confirmarse. Este programa no estima el MOS.

La versión publicada solicita la carpeta como argumento y elimina la ruta personal predeterminada del original. Se conservan las operaciones estadísticas.
