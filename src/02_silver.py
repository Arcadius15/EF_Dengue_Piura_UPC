# -*- coding: utf-8 -*-
"""Paso 2 - Curacion Silver (doc: secciones 2.2 etapa 4 y 2.3).

Filtra Piura, valida ano/semana/ubigeo, normaliza tipos y nombres, homologa los
nombres del actualizado con el catalogo del historico y escribe reporte de calidad.
Reglas: los duplicados exactos se documentan, NO se eliminan (sin ID de caso);
los registros fuera de rango se excluyen y se cuantifican.
"""
import os
import numpy as np
import pandas as pd

RAW_H = "datos_abiertos_vigilancia_dengue_2000_2025_0.csv"
RAW_A = "dataset_dengue_actualizado.csv"
PIURA = "PIURA"
UBIGEO_PAT = r"^20\d{4}$"


def _leer_csv(ruta, dtype=None):
    try:
        return pd.read_csv(ruta, dtype=dtype, low_memory=False)
    except UnicodeDecodeError:
        return pd.read_csv(ruta, dtype=dtype, low_memory=False, encoding="latin-1")


def main():
    os.makedirs("data/silver", exist_ok=True)
    log = ["# Reporte de calidad (Silver)", ""]

    # ---- Historico MINSA ----
    h = _leer_csv(RAW_H, dtype={"ubigeo": str, "localcod": str})
    log += [f"## Historico MINSA", f"- Filas originales: {len(h):,}"]
    h = h[h["departamento"].str.strip().str.upper() == PIURA].copy()
    log += [f"- Filas Piura: {len(h):,}"]
    h["ano"] = pd.to_numeric(h["ano"], errors="coerce")
    h["semana"] = pd.to_numeric(h["semana"], errors="coerce")
    h["ubigeo"] = h["ubigeo"].astype("string").str.strip().str.zfill(6)
    ok = (h["ano"].between(2000, 2025) & h["semana"].between(1, 53)
          & h["ubigeo"].str.fullmatch(UBIGEO_PAT).fillna(False))
    log += [f"- Excluidas por ano/semana/ubigeo fuera de rango: {(~ok).sum():,}"]
    h = h[ok]
    h["tipo_dx"] = h["tipo_dx"].fillna("SIN_DATO").astype(str).str.strip().str.upper()
    dup = int(h.duplicated().sum())
    log += [f"- Duplicados exactos en Piura: {dup:,} (se conservan, sin ID para decidir)"]
    h["provincia"] = h["provincia"].str.strip().str.upper()
    h["distrito"] = h["distrito"].str.strip().str.upper()
    cols = ["departamento", "provincia", "distrito", "ubigeo", "ano", "semana",
            "tipo_dx", "enfermedad", "edad", "sexo"]
    h[cols].to_csv("data/silver/silver_historico_piura.csv", index=False)

    # Catalogo ubigeo -> nombre oficial (nombre mas frecuente del historico)
    cat = (h.groupby("ubigeo")[["provincia", "distrito"]]
             .agg(lambda s: s.mode().iat[0]).reset_index())
    cat.to_csv("data/silver/catalogo_ubigeo_piura.csv", index=False)

    # ---- Actualizado (sala / corte) ----
    a = _leer_csv(RAW_A, dtype={"UBIGEO": str})
    log += ["", "## dataset_dengue_actualizado.csv", f"- Filas originales: {len(a):,}"]
    a = a[a["DEPARTAMENTO"].str.strip().str.upper() == PIURA].copy()
    log += [f"- Filas Piura: {len(a):,}"]
    a["UBIGEO"] = a["UBIGEO"].astype("string").str.strip().str.zfill(6)
    a["ANO"] = pd.to_numeric(a["ANO"], errors="coerce")
    a["SEMANA"] = pd.to_numeric(a["SEMANA_NOTIFICACION"], errors="coerce")
    ok = (a["ANO"].between(2000, 2026) & a["SEMANA"].between(1, 53)
          & a["UBIGEO"].str.fullmatch(UBIGEO_PAT).fillna(False))
    log += [f"- Excluidas por ano/semana/ubigeo fuera de rango: {(~ok).sum():,}"]
    a = a[ok].copy()
    variantes = (a.groupby("UBIGEO")["DISTRITO"].agg(lambda s: s.dropna().unique().tolist())
                   .loc[lambda s: s.str.len() > 1])
    log += [f"- UBIGEO con variantes de nombre en la fuente: "
            f"{ {k: v for k, v in variantes.items()} } (se homologa con el catalogo)"]
    a = a.drop(columns=["PROVINCIA", "DISTRITO", "DEPARTAMENTO"])
    a = a.merge(cat, left_on="UBIGEO", right_on="ubigeo", how="left")
    sin_cat = int(a["distrito"].isna().sum())
    log += [f"- Filas con UBIGEO fuera del catalogo del historico: {sin_cat:,}"]
    a = a[a["distrito"].notna()].rename(columns={"UBIGEO": "ubigeo", "ANO": "ano", "SEMANA": "semana"})
    a["semana"] = a["semana"].astype(int)
    a["ano"] = a["ano"].astype(int)
    silver_a = a[["ubigeo", "provincia", "distrito", "ano", "semana", "FECHA_CORTE"]].copy()
    silver_a["tipo_dx"] = np.nan  # la fuente no trae tipo de diagnostico
    silver_a.to_csv("data/silver/silver_actualizado_piura.csv", index=False)
    log += [f"- Filas silver actualizado: {len(silver_a):,} | Cortes FECHA_CORTE: "
            f"{sorted(silver_a['FECHA_CORTE'].dropna().unique().tolist())}"]

    with open("reportes/calidad_silver.md", "w", encoding="utf-8") as f:
        f.write("\n".join(log))
    print(f"[02_silver] Historico: {len(h):,} filas | Actualizado: {len(silver_a):,} filas")


if __name__ == "__main__":
    main()
