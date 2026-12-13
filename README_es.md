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
| 6. Priorización semanal | `src/06_priorizacion.py` | `reportes/evaluacion_priorizacion.csv/.md`, `data/gold/priorizacion_elegida.csv` |
| 7. Export Power BI | `src/07_export_powerbi.py` | **`salida/powerbi_dengue_piura.csv`** |

## Problema y solución (feedback del profesor)

El trabajo se orienta a la **necesidad** de decidir qué distritos de Piura
revisar primero cada semana (no a la falta de datos). La solución propuesta es
una **lista semanal de 5 distritos priorizados con sus motivos**, que se evalúa
contra reglas alternativas: se simula cada semana de 2023-2025 usando solo la
información disponible hasta ese momento y se compara cuántos aumentos
relevantes (definidos por adelantado: casos ≥ max(5, 2× media móvil de 8
semanas previas)) anticipa cada regla con el mismo cupo de 5 distritos.

Resultado en el periodo de prueba: la regla de **aumento reciente** logra
precision@5 = 0.375 y cobertura 0.292, superando a la regla ingenua de casos
acumulados (0.270 / 0.210) y a la combinación con pronóstico (0.342 / 0.266);
por eso la lista que llega a Power BI usa la regla simple y el pronóstico queda
como evidencia de que no aporta valor extra en esta selección.

## Cómo abrirlo en Power BI Desktop

1. Abrir Power BI Desktop.
2. **Obtener datos → Texto/CSV** → seleccionar `salida/powerbi_dengue_piura.csv`.
3. Cargar. Columnas clave: `ano`, `semana`, `periodo`, `provincia`, `distrito`,
   `casos_total`, `casos_confirmados`, `casos_probables`, `pred_t1`, `modelo`,
   `cluster_id`, `nivel_territorial`, `senal_anomalia`, `senales`, `fuente`.
4. Visualizaciones sugeridas (doc, sección 4): **lista semanal priorizada**
   (`prioridad` 1-5 con `motivo`, filtrar `periodo >= 2023-S01`), serie semanal
   con promedio móvil (`ma4`), ranking y mapa por distrito, observado vs.
   estimado (`casos_total` vs. `pred_t1`), tabla de anomalías
   (`senal_anomalia = True`).

**Fuente 2026:** la columna `fuente` distingue `historico_minsa_2000_2025` de
`sala_actualizado_2026` (corte 02/07/2026 en el archivo; el doc cita el corte
16/11/2026 — discrepancia documentada). Las filas 2023/2025 del actualizado se
excluyen de la salida porque duplicarían al histórico; el tipo de diagnóstico no
existe en esa fuente (`casos_confirmados`/`casos_probables` vacíos).

## Decisiones y limitaciones (doc, sección 5)

- **1 fila = 1 caso notificado** en ambas fuentes (no hay columna de conteo); el
  agregado cuenta filas.
- **Cero vs. faltante (regla del doc 2.3):** si un distrito tiene al menos un
  registro en un año, sus semanas sin filas son **ceros reportados** (el
  distrito estaba notificando); si el distrito no tiene registros en todo el
  año, esas semanas son **faltantes reales** (`sin_datos = True`,
  `casos_total` vacío). Un faltante propaga NaN a rezagos y promedios: nunca se
  trató como cero.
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
