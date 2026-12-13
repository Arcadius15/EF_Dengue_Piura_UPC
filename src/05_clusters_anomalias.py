# -*- coding: utf-8 -*-
"""Paso 5 - Segmentacion territorial (K-means) y deteccion de anomalias (doc: 1.5 y 1.6).

Clusters: una fila por distrito con indicadores del periodo completo, variables
escaladas, k elegido por silueta (tabla completa reportada). Sin denominador
poblacional en la fuente, no se calcula incidencia (limitacion del doc 5.2).
Anomalias: senales para revision, no conclusiones automaticas.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

KS = range(2, 9)


def _mad(w):
    return np.median(np.abs(w - np.median(w)))


def main():
    g = pd.read_csv("data/gold/gold_historico_piura.csv", dtype={"ubigeo": str},
                    low_memory=False)

    # ---- Indicadores por distrito (vectorizado, sin groupby.apply) ----
    per = g.groupby("ubigeo").agg(
        media_semanal=("casos_total", "mean"),
        desv_semanal=("casos_total", "std"),
        max_semanal=("casos_total", "max"),
        actividad=("casos_total", lambda s: (s > 0).sum() / max(s.notna().sum(), 1)),
    ).reset_index()
    rec = g[g["ano"] >= 2021].groupby("ubigeo")["casos_total"].mean().rename("reciente")
    ant = g[g["ano"] < 2021].groupby("ubigeo")["casos_total"].mean().rename("anterior")
    per = per.merge(rec, on="ubigeo").merge(ant, on="ubigeo")
    per["tendencia"] = per["reciente"] / (per["anterior"] + 1.0)
    pico = (g.groupby(["ubigeo", "semana"])["casos_total"].mean().reset_index()
              .sort_values("casos_total", ascending=False)
              .drop_duplicates("ubigeo").rename(columns={"semana": "pico_semana"})
              [["ubigeo", "pico_semana"]])
    per = per.merge(pico, on="ubigeo")

    X = StandardScaler().fit_transform(per.drop(columns="ubigeo").fillna(0))
    sil = {}
    for k in KS:
        km = KMeans(n_clusters=k, n_init=10, random_state=42)
        et = km.fit_predict(X)
        sil[k] = silhouette_score(X, et)
    k_best = max(sil, key=sil.get)
    et = KMeans(n_clusters=k_best, n_init=10, random_state=42).fit_predict(X)
    per["cluster_id"] = et
    # Etiqueta de nivel por media de casos del cluster
    orden = per.groupby("cluster_id")["media_semanal"].mean().rank().sort_values()
    etiquetas = {c: lbl for c, lbl in zip(orden.index,
                np.array(["Muy bajo", "Bajo", "Medio", "Alto", "Muy alto"])[:len(orden)])}
    per["nivel_territorial"] = per["cluster_id"].map(etiquetas)
    per[["ubigeo", "cluster_id", "nivel_territorial"]].to_csv(
        "data/gold/distritos_cluster.csv", index=False)

    perf = (per.groupby(["cluster_id", "nivel_territorial"])
              .agg(distritos=("ubigeo", "count"), media_semanal=("media_semanal", "mean"),
                   actividad=("actividad", "mean"), tendencia=("tendencia", "mean"))
              .reset_index())
    with open("reportes/clusters.md", "w", encoding="utf-8") as f:
        f.write("# Segmentacion territorial (K-means)\n\n"
                "| k | Silueta |\n|---|---|\n"
                + "\n".join(f"| {k} | {v:.3f} |" for k, v in sil.items())
                + f"\n\n**k elegido: {k_best}** (mayor silueta).\n\n"
                + perf.to_markdown(index=False)
                + "\n\nPertenecer a un cluster NO equivale a un nivel de riesgo sanitario: "
                "es un agrupamiento de patrones comparables.\n")

    # ---- Anomalias por distrito-semana (vectorizado) ----
    g = g.sort_values(["ubigeo", "ord"]).copy()
    g["prev"] = g.groupby("ubigeo")["casos_total"].shift(1)
    g["ma8"] = g.groupby("ubigeo")["prev"].transform(lambda s: s.rolling(8).mean())
    g["mad8"] = g.groupby("ubigeo")["prev"].transform(lambda s: s.rolling(8).apply(_mad, raw=True))
    g["q1"] = g.groupby("ubigeo")["casos_total"].transform(lambda s: s.quantile(0.25))
    g["q3"] = g.groupby("ubigeo")["casos_total"].transform(lambda s: s.quantile(0.75))
    umbral_iqr = g["q3"] + 1.5 * (g["q3"] - g["q1"])

    s_var = (g["prev"] > 0) & (g["casos_total"] >= np.maximum(5, 2 * g["prev"]))
    s_mm = (g["mad8"] > 0) & (g["casos_total"] >= np.maximum(5, g["ma8"] + 3 * 1.4826 * g["mad8"]))
    s_iqr = (g["casos_total"] > 0) & (g["casos_total"] >= np.maximum(5, umbral_iqr))
    g["senal_anomalia"] = s_var | s_mm.fillna(False) | s_iqr

    def _lista(row):
        n = [n for s, n in zip((row.s_var, row.s_mm, row.s_iqr),
                               ("variacion", "media_movil", "iqr")) if s]
        return ", ".join(n)
    tmp = pd.DataFrame({"s_var": s_var, "s_mm": s_mm.fillna(False), "s_iqr": s_iqr})
    g["senales"] = tmp.apply(_lista, axis=1)

    alertas = g[g["senal_anomalia"]][["ubigeo", "distrito", "ano", "semana",
                                      "casos_total", "senales"]]
    alertas.to_csv("reportes/anomalias.csv", index=False)
    g[["ubigeo", "ano", "semana", "senal_anomalia", "senales"]].to_csv(
        "data/gold/anomalias_flags.csv", index=False)

    print(f"[05_clusters_anomalias] k={k_best} (silueta {sil[k_best]:.3f}) | "
          f"anomalias: {len(alertas):,} senales en {len(g):,} semanas")


if __name__ == "__main__":
    main()
