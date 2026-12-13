# -*- coding: utf-8 -*-
"""Paso 7 - Exportacion del archivo unico para Power BI (pedido del usuario).

salida/powerbi_dengue_piura.csv: 1 fila por distrito-semana con casos, variables
derivadas, prediccion del mejor modelo, cluster, anomalias y la priorizacion
semanal elegida (prioridad 1-5 con motivo). El historico MINSA 2000-2025 y las
semanas 2026 del actualizado van en la misma tabla diferenciados por la columna
`fuente`; las filas 2023/2025 del actualizado se excluyen porque duplicarian al
historico (doc: no concatenar fuentes sin comprobar equivalencia).
"""
import os
import numpy as np
import pandas as pd

PRED = "pred_t1"


def main():
    os.makedirs("salida", exist_ok=True)
    g = pd.read_csv("data/gold/gold_historico_piura.csv", dtype={"ubigeo": str},
                    low_memory=False)
    cl = pd.read_csv("data/gold/distritos_cluster.csv", dtype={"ubigeo": str})
    an = pd.read_csv("data/gold/anomalias_flags.csv", dtype={"ubigeo": str},
                     low_memory=False)[["ubigeo", "ano", "semana",
                                        "senal_anomalia", "senales"]]
    pred = pd.read_csv("data/gold/predicciones.csv", dtype={"ubigeo": str},
                       low_memory=False)

    h = g.merge(cl, on="ubigeo", how="left").merge(an, on=["ubigeo", "ano", "semana"],
                                                  how="left")
    h = h.merge(pred[["ubigeo", "ano", "semana", "particion", "modelo", PRED]],
                on=["ubigeo", "ano", "semana"], how="left")
    h["fuente"] = "historico_minsa_2000_2025"
    h["senales"] = h["senales"].fillna("")
    h["senal_anomalia"] = h["senal_anomalia"].fillna(False)

    # Priorizacion semanal (regla elegida en 06): prioridad 1-5 y motivo visible
    prio = pd.read_csv("data/gold/priorizacion_elegida.csv", dtype={"ubigeo": str})
    h = h.merge(prio[["ubigeo", "ano", "semana", "rank", "motivo"]]
                .rename(columns={"rank": "prioridad"}),
                on=["ubigeo", "ano", "semana"], how="left")
    h["prioridad"] = h["prioridad"].astype("Int64")

    a = pd.read_csv("data/gold/gold_actualizado_piura.csv", dtype={"ubigeo": str},
                    low_memory=False)
    a26 = a[a["ano"] == 2026].copy()
    a26 = a26.merge(cl, on="ubigeo", how="left")
    a26["fuente"] = "sala_actualizado_2026"
    a26["casos_confirmados"] = pd.NA
    a26["casos_probables"] = pd.NA
    a26["casos_otros"] = pd.NA
    a26["sin_datos"] = False
    a26["senales"] = ""
    a26["senal_anomalia"] = False

    cols = ["fuente", "ano", "semana", "periodo", "ubigeo", "departamento",
            "provincia", "distrito", "casos_total", "casos_confirmados",
            "casos_probables", "casos_otros", "sin_datos", "lag1", "lag2",
            "lag3", "lag4", "ma4", "var_pct", "lag52", "sin_sem", "cos_sem",
            "pred_t1", "modelo", "particion", "cluster_id", "nivel_territorial",
            "senal_anomalia", "senales", "prioridad", "motivo"]
    for df, dep in ((h, "PIURA"), (a26, "PIURA")):
        df["departamento"] = dep
        df["periodo"] = df["ano"].astype(str) + "-S" + df["semana"].astype(int).astype(str).str.zfill(2)
    a26["FECHA_CORTE"] = a26["FECHA_CORTE"].fillna("")
    a26 = a26.assign(**{c: np.nan for c in ("lag1", "lag2", "lag3", "lag4", "ma4",
                                            "var_pct", "lag52", "sin_sem", "cos_sem")})
    out = pd.concat([h, a26], ignore_index=True, sort=False)
    out["fecha_corte"] = ""
    fechas = a26.groupby("semana")["FECHA_CORTE"].agg(
        lambda s: str(s.dropna().iloc[0]) if s.dropna().size else "")
    out.loc[out["fuente"] == "sala_actualizado_2026", "fecha_corte"] = \
        out.loc[out["fuente"] == "sala_actualizado_2026", "semana"].map(fechas).fillna("")
    for c in ("particion", "pred_t1", "modelo", "cluster_id", "nivel_territorial"):
        if c not in out:
            out[c] = pd.NA
    out["prioridad"] = out.get("prioridad", pd.Series(pd.NA, index=out.index)).astype("Int64")
    out["motivo"] = out.get("motivo", "")
    out["motivo"] = out["motivo"].fillna("")
    out = out[cols + ["fecha_corte"]]
    out.to_csv("salida/powerbi_dengue_piura.csv", index=False, encoding="utf-8-sig")

    print(f"[07_export] salida/powerbi_dengue_piura.csv: {len(out):,} filas | "
          f"historico {int((out['fuente'] != 'sala_actualizado_2026').sum()):,} | "
          f"sala 2026 {int((out['fuente'] == 'sala_actualizado_2026').sum()):,}")


if __name__ == "__main__":
    main()
