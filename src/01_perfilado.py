# -*- coding: utf-8 -*-
"""Paso 1 - Perfilado de las fuentes originales (doc: seccion 2.2 etapas 3 y 5.1).

Genera reportes/perfilado_historico.md, reportes/perfilado_actualizado.md y
reportes/diccionario_datos.md. No modifica los CSV originales.
"""
import os
import pandas as pd

RAW_H = "datos_abiertos_vigilancia_dengue_2000_2025_0.csv"
RAW_A = "dataset_dengue_actualizado.csv"


def _leer_csv(ruta, dtype=None):
    try:
        return pd.read_csv(ruta, dtype=dtype, low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(ruta, dtype=dtype, low_memory=False, encoding="latin-1")


def _perfil(df, titulo):
    lineas = [f"# Perfilado: {titulo}", "", f"Filas: **{len(df):,}**", "",
              "## Columnas", "", "| Columna | Nulos | % Nulos | Unicos | Ejemplo |",
              "|---|---|---|---|---|"]
    for c in df.columns:
        nulos = int(df[c].isna().sum())
        ejemplo = "-" if nulos == len(df) else str(df[c].dropna().iloc[0])[:40]
        lineas.append(f"| {c} | {nulos:,} | {nulos / len(df):.1%} | {df[c].nunique(dropna=True):,} | {ejemplo} |")
    dup = int(df.duplicated().sum())
    lineas += ["", "## Duplicados exactos", "",
               f"{dup:,} filas identicas ({dup / len(df):.1%}). Sin identificador de caso no se puede "
               "determinar si son duplicados reales: se conservan y se documenta (regla del doc 2.3)."]
    return "\n".join(lineas)


def main():
    os.makedirs("reportes", exist_ok=True)

    h = _leer_csv(RAW_H, dtype={"ubigeo": str, "localcod": str})
    rep = _perfil(h, "MINSA - Vigilancia epidemiologica de dengue 2000-2025")
    h["ano"] = pd.to_numeric(h["ano"], errors="coerce")
    h["semana"] = pd.to_numeric(h["semana"], errors="coerce")
    por_ano = h.groupby("ano").size()
    rep += "\n\n## Cobertura por ano\n\n| Ano | Filas |\n|---|---|\n"
    rep += "\n".join(f"| {int(a)} | {n:,} |" for a, n in por_ano.items())
    if "tipo_dx" in h.columns:
        tipos = h["tipo_dx"].value_counts(dropna=False)
        rep += "\n\n## Categorias de tipo_dx (todas las filas)\n\n| tipo_dx | Filas |\n|---|---|\n"
        rep += "\n".join(f"| {k} | {v:,} |" for k, v in tipos.items())
    with open("reportes/perfilado_historico.md", "w", encoding="utf-8") as f:
        f.write(rep)

    a = _leer_csv(RAW_A, dtype={"UBIGEO": str})
    rep = _perfil(a, "dataset_dengue_actualizado.csv (sala situacional / actualizacion)")
    for c in ("FECHA_CORTE", "FECHA_INGRESO", "ANO"):
        if c in a.columns:
            rep += f"\n\nValores de **{c}**: {sorted(a[c].dropna().unique().tolist())}"
    with open("reportes/perfilado_actualizado.md", "w", encoding="utf-8") as f:
        f.write(rep)

    dic = """# Diccionario de datos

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
"""
    with open("reportes/diccionario_datos.md", "w", encoding="utf-8") as f:
        f.write(dic)

    print(f"[01_perfilado] Historico: {len(h):,} filas | Actualizado: {len(a):,} filas | reportes/ escritos")


if __name__ == "__main__":
    main()
