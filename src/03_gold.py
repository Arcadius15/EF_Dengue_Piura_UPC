# -*- coding: utf-8 -*-
"""Paso 3 - Capa Gold (doc: secciones 2.2 etapa 6 y 1.3).

Agrega por distrito-semana, arma la malla completa de semanas por distrito
(marcando sin_registro para no confundir cero con faltante) y calcula variables
derivadas SOLO con informacion pasada: rezagos t-1..t-4, promedio movil de las
4 semanas previas, variacion semanal, misma semana del ano anterior y
estacionalidad seno/coseno.
"""
import os
import numpy as np
import pandas as pd

ANOS = range(2000, 2026)
SEMANAS = range(1, 54)


def _ord(df):
    return (df["ano"] - 2000) * 53 + df["semana"]


def _derivar(g):
    g = g.sort_values("ord").copy()
    for k in (1, 2, 3, 4):
        g[f"lag{k}"] = g.groupby("ubigeo", sort=False)["casos_total"].shift(k)
    g["lag52"] = g.groupby("ubigeo", sort=False)["casos_total"].shift(52)
    g["ma4"] = (g.groupby("ubigeo", sort=False)["casos_total"]
                  .transform(lambda s: s.shift(1).rolling(4).mean()))
    g["var_pct"] = np.where(g["lag1"] > 0, g["casos_total"] / g["lag1"] - 1, 0.0)
    sm = g["semana"].where(g["semana"] <= 52, 1)
    g["sin_sem"] = np.sin(2 * np.pi * sm / 52)
    g["cos_sem"] = np.cos(2 * np.pi * sm / 52)
    g["ord"] = _ord(g)
    return g


def main():
    os.makedirs("data/gold", exist_ok=True)
    h = pd.read_csv("data/silver/silver_historico_piura.csv",
                    dtype={"ubigeo": str}, low_memory=False)
    cat = pd.read_csv("data/silver/catalogo_ubigeo_piura.csv", dtype={"ubigeo": str})

    conteos = (h.groupby(["ubigeo", "ano", "semana", "tipo_dx"]).size()
                 .unstack("tipo_dx", fill_value=0).reset_index())
    for col in ("C", "P"):
        if col not in conteos:
            conteos[col] = 0
    conteos["casos_total"] = conteos[["C", "P"]].sum(axis=1) + \
        conteos.drop(columns=["ubigeo", "ano", "semana", "C", "P"]).sum(axis=1)
    conteos = conteos.rename(columns={"C": "casos_confirmados", "P": "casos_probables"})
    conteos = conteos[["ubigeo", "ano", "semana", "casos_confirmados",
                       "casos_probables", "casos_total"]]

    malla = cat[["ubigeo", "provincia", "distrito"]].merge(
        pd.MultiIndex.from_product([cat["ubigeo"], ANOS, SEMANAS],
                                   names=["ubigeo", "ano", "semana"])
        .to_frame(index=False), on="ubigeo", how="left")
    g = malla.merge(conteos, on=["ubigeo", "ano", "semana"], how="left")
    g["sin_registro"] = g["casos_total"].isna()
    for col in ("casos_confirmados", "casos_probables", "casos_total"):
        g[col] = g[col].fillna(0).astype(int)
    g["casos_otros"] = g["casos_total"] - g["casos_confirmados"] - g["casos_probables"]
    g["ord"] = _ord(g)
    g = _derivar(g)
    g["casos_t1"] = g.groupby("ubigeo", sort=False)["casos_total"].shift(-1)
    g.to_csv("data/gold/gold_historico_piura.csv", index=False)

    a = pd.read_csv("data/silver/silver_actualizado_piura.csv", dtype={"ubigeo": str},
                    low_memory=False)
    ga = (a.groupby(["ubigeo", "provincia", "distrito", "ano", "semana", "FECHA_CORTE"])
            .size().reset_index(name="casos_total"))
    ga.to_csv("data/gold/gold_actualizado_piura.csv", index=False)

    print(f"[03_gold] Historico: {len(g):,} filas distrito-semana "
          f"({int(g['sin_registro'].sum()):,} sin registro) | Actualizado: {len(ga):,} filas")


if __name__ == "__main__":
    main()
