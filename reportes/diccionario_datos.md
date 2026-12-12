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

casos_confirmados, casos_probables, casos_otros, casos_total (conteos); sin_registro
(True = semana en la malla sin filas en la fuente: se publica como 0 marcado, el doc exige
no confundir cero con faltante); lag1..lag4, ma4, var_pct, lag52 (variables derivadas SOLO
con información pasada); sin_sem, cos_sem (estacionalidad); ord (índice temporal continuo).

## Salida Power BI (salida/powerbi_dengue_piura.csv) - 1 fila = distrito-semana

Todo lo anterior + fuente (historico_minsa_2000_2025 / sala_actualizado_2026), periodo
(AAAA-Sss), pred_t1 y modelo (predicción de la semana siguiente del mejor modelo),
cluster_id y nivel_territorial (K-means), senal_anomalia y senales (registro de anomalías).
