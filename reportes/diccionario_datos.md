# Diccionario de datos

## Histórico MINSA (silver_historico_piura.csv) - 1 fila = 1 caso notificado

| Variable | Tipo | Uso |
|---|---|---|
| departamento / provincia / distrito | categórica | Filtro territorial y agrupación |
| ubigeo | identificador (6 dígitos, 20xxxx = Piura) | Clave geográfica |
| ano / semana | entero (2000-2025 / 1-53) | Orden temporal, estacionalidad y rezagos |
| tipo_dx | categórica (C=confirmado, P=probable) | Desagregación de casos |
| enfermedad | categórica | Diagnóstico (A97.x dengue) |
| edad / sexo | numérica / categórica | Contexto (no se usa en el agregado) |

## Actualizado (silver_actualizado_piura.csv) - 1 fila = 1 caso, sin tipo_dx

| Variable | Tipo | Uso |
|---|---|---|
| ubigeo / provincia / distrito | id / categórica | Clave geográfica (nombres homologados con catálogo del histórico) |
| ano / semana | entero | Semana de notificación |
| fecha_corte | fecha (AAAAMMDD) | Trazabilidad del corte |

## Gold (gold_historico_piura.csv) - 1 fila = distrito-semana

casos_confirmados, casos_probables, casos_otros, casos_total (conteos); sin_datos
(True = el distrito no tiene NINGÚN registro en ese año: faltante real, casos_total
vacío; las semanas sin filas de un distrito con registros en el año se consideran
cero casos reportados); lag1..lag4, ma4, var_pct, lag52 (variables derivadas SOLO
con información pasada; un faltante propaga NaN, nunca se trató como 0);
sin_sem, cos_sem (estacionalidad); ord (índice temporal continuo);
ma8_prev y aumento (base de la priorización semanal).

## Priorización (06_priorizacion.py, doc: feedback del profesor - la solución
responde a la necesidad de decidir qué distritos revisar primero)

Reglas comparadas con 5 distritos por semana en 2023-2025: acumulados (ingenua),
aumento (casos - media móvil 8 semanas previas) y aumento+pronóstico.
Aumento relevante: casos >= max(5, 2 × media móvil de 8 semanas previas).
Métricas: precision@5 y cobertura (reportes/evaluacion_priorizacion.md).

## Salida Power BI (salida/powerbi_dengue_piura.csv) - 1 fila = distrito-semana

Todo lo anterior + fuente (historico_minsa_2000_2025 / sala_actualizado_2026),
periodo (AAAA-Sss), pred_t1 y modelo (predicción de la semana siguiente del mejor
modelo), cluster_id y nivel_territorial (K-means), senal_anomalia y senales
(registro de anomalías), prioridad (1-5 en las semanas evaluadas) y motivo
(aumento, pronóstico y acumulados del distrito seleccionado).
