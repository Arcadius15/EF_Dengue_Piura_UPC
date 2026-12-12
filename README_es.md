# Análisis y predicción de zonas de riesgo de dengue en Piura — Pipeline Docker + Power BI

Implementación del **Avance 02 - Grupo 2** con las herramientas del documento:
Python + pandas + scikit-learn en Docker, almacenamiento por capas en CSV/Parquet
(raw → silver → gold), sin PostgreSQL (el doc la reserva para consulta multiusuario)
y sin Spark/NiFi (el volumen no lo justifica).

## Cómo ejecutar todo

**Terminal (Windows) o doble clic:** `correr.bat` — usa Docker si está
disponible y, si no, Python local con uv (crea `.venv`).

**VS Code:** abrir la carpeta y ejecutar la tarea **Correr pipeline (Docker o
uv)** (Terminal → Ejecutar tarea…), que llama al mismo script.

**Directo con Docker:**

```bash
docker compose up --build
```

El contenedor instala las dependencias con **uv** (`requirements.txt`) y ejecuta
el pipeline completo (`src/run_all.py`), escribiendo los resultados en `data/`,
`reportes/` y `salida/`. Los CSV originales de la raíz no se modifican.

## Etapas y productos

| Paso | Script | Producto |
|---|---|---|
| 1. Perfilado | `src/01_perfilado.py` | `reportes/perfilado_historico.md`, `reportes/perfilado_actualizado.md`, `reportes/diccionario_datos.md` |
| 2. Curación Silver | `src/02_silver.py` | `data/silver/*.csv`, `reportes/calidad_silver.md`, catálogo UBIGEO |
| 3. Gold | `src/03_gold.py` | `data/gold/gold_historico_piura.csv` (distrito-semana, malla completa con `sin_registro`), `data/gold/gold_actualizado_piura.csv` |
| 4. Modelos | `src/04_modelos.py` | `reportes/metricas_modelos.csv`, `reportes/metricas_por_distrito.csv`, `reportes/metricas_resumen.md`, `data/gold/predicciones.csv` |
| 5. Clusters y anomalías | `src/05_clusters_anomalias.py` | `reportes/clusters.md`, `reportes/anomalias.csv`, `data/gold/distritos_cluster.csv` |
| 6. Export Power BI | `src/06_export_powerbi.py` | **`salida/powerbi_dengue_piura.csv`** |

## Cómo abrirlo en Power BI Desktop

1. Abrir Power BI Desktop.
2. **Obtener datos → Texto/CSV** → seleccionar `salida/powerbi_dengue_piura.csv`.
3. Cargar. Columnas clave: `ano`, `semana`, `periodo`, `provincia`, `distrito`,
   `casos_total`, `casos_confirmados`, `casos_probables`, `pred_t1`, `modelo`,
   `cluster_id`, `nivel_territorial`, `senal_anomalia`, `senales`, `fuente`.
4. Visualizaciones sugeridas (doc, sección 4): serie semanal con promedio móvil
   (`ma4`), ranking y mapa por distrito, observado vs. estimado (`casos_total`
   vs. `pred_t1`), tabla de anomalías (`senal_anomalia = True`).

**Fuente 2026:** la columna `fuente` distingue `historico_minsa_2000_2025` de
`sala_actualizado_2026` (corte 02/07/2026 en el archivo; el doc cita el corte
16/11/2026 — discrepancia documentada). Las filas 2023/2025 del actualizado se
excluyen de la salida porque duplicarían al histórico; el tipo de diagnóstico no
existe en esa fuente (`casos_confirmados`/`casos_probables` vacíos).

## Decisiones y limitaciones (doc, sección 5)

- **1 fila = 1 caso notificado** en ambas fuentes (no hay columna de conteo); el
  agregado cuenta filas.
- **Cero vs. faltante:** la malla completa marca `sin_registro = True` cuando la
  semana no tiene filas en la fuente; el cero publicado es un supuesto
  documentado, no un dato observado.
- **Duplicados exactos (~25 mil en Piura):** sin ID de caso no se pueden
  eliminar con certeza; se conservan y documenta (regla del doc 2.3).
- **Partición cronológica:** entrenamiento 2000-2019, validación 2020-2022,
  prueba 2023-2025; sin fuga temporal (todas las variables derivadas usan solo
  información pasada).
- **SVR** se entrena con una submuestra de 20.000 filas (no escala a la serie
  completa).
- **Sin incidencia territorial:** no hay denominador poblacional por año y
  distrito en las fuentes; el doc prohíbe comparaciones sin denominador válido.
- **Anomalías:** señales para revisión (variación semanal, media móvil + MAD
  robusta, IQR), no confirmación de brotes.
