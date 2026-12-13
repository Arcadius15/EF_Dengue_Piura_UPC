# -*- coding: utf-8 -*-
"""Paso 6 - Priorizacion semanal de distritos y evaluacion de reglas.

Respuesta al feedback del profesor: el proyecto se orienta a la NECESIDAD de
decidir que distritos revisar primero cada semana (no a la falta de datos).

Reglas comparadas (misma capacidad: 5 distritos por semana, solo datos
disponibles hasta la semana t):
  R1 acumulados     - distritos con mas casos acumulados hasta t (la regla ingenua).
  R2 aumento        - mayor (casos de t - media movil de 8 semanas previas).
  R3 aumento+pronos - aumento + pronostico de la semana siguiente (Random Forest).

Aumento relevante (verdad de referencia, definido ANTES de evaluar): semana con
casos >= max(5, 2 x media movil de las 8 semanas previas) en el distrito.

Metricas en el periodo de prueba 2023-2025:
  precision@5  - de los distritos seleccionados, fraccion que registra un aumento
                 relevante en las 2 semanas siguientes.
  cobertura    - de los aumentos relevantes ocurridos, fraccion que alguna
                 seleccion anticipó.
La regla elegida se usa en la salida de Power BI (columnas prioridad y motivo).
"""
import numpy as np
import pandas as pd

TOP_K = 5
ANO_INI_EVAL, ANO_FIN_EVAL = 2023, 2025


def _elegir_regla(met):
    # mayor precision@5; empate -> mayor cobertura; empate -> R2 antes que R3 antes que R1
    orden = {"aumento": 0, "aumento_pronostico": 1, "acumulados": 2}
    m = met.assign(_o=met["regla"].map(orden)).sort_values(
        ["precision5", "cobertura", "_o"], ascending=[False, False, True])
    return m.iloc[0]["regla"]


def main():
    g = pd.read_csv("data/gold/gold_historico_piura.csv", dtype={"ubigeo": str},
                    low_memory=False).sort_values(["ubigeo", "ord"]).reset_index(drop=True)
    pred = pd.read_csv("data/gold/predicciones.csv", dtype={"ubigeo": str},
                       low_memory=False)[["ubigeo", "ano", "semana", "pred_t1"]]

    g["ma8_prev"] = g.groupby("ubigeo")["casos_total"].transform(
        lambda s: s.shift(1).rolling(8, min_periods=4).mean())
    g["aumento"] = g["casos_total"] - g["ma8_prev"]
    g["acum"] = g.groupby("ubigeo")["casos_total"].transform(lambda s: s.fillna(0).cumsum())
    g = g.merge(pred, on=["ubigeo", "ano", "semana"], how="left")

    ev = g["casos_total"].notna() & g["ma8_prev"].notna() & \
         (g["casos_total"] >= np.maximum(5, 2 * g["ma8_prev"]))
    g["evento"] = ev

    eva = g[g["ano"].between(ANO_INI_EVAL, ANO_FIN_EVAL)].copy()
    sems = sorted(eva["ord"].unique())

    reglas = ["acumulados", "aumento", "aumento_pronostico"]
    sel_rows, hits = [], {r: set() for r in reglas}  # hits: eventos (ord,ubigeo) anticipados
    n_sel = {r: 0 for r in reglas}

    for t in sems:
        w = eva[eva["ord"] == t]
        # verdad: eventos en t+1 y t+2
        fut = set(g.loc[g["ord"].isin((t + 1, t + 2)) & g["evento"], "ubigeo"])
        if not fut:
            continue
        for regla in reglas:
            if regla == "acumulados":
                cand = w[w["acum"] > 0].sort_values(["acum", "ubigeo"],
                                                    ascending=[False, True])
            else:
                base = w[w["aumento"].notna()].copy()
                if regla == "aumento_pronostico":
                    base["score"] = base["aumento"] + base["pred_t1"].fillna(0)
                else:
                    base["score"] = base["aumento"]
                cand = base.sort_values(["score", "ubigeo"], ascending=[False, True])
            top = cand.head(TOP_K)
            n_sel[regla] += len(top)
            for _, row in top.iterrows():
                if row["ubigeo"] in fut:
                    hits[regla].add((t, row["ubigeo"]))
                sel_rows.append({"regla": regla, "ord": t, "ano": row["ano"],
                                 "semana": row["semana"], "ubigeo": row["ubigeo"],
                                 "score": round(float(row.get("acum", np.nan))
                                                if regla == "acumulados"
                                                else float(row["score"]), 2)})

    n_eventos = int(g[g["ano"].between(ANO_INI_EVAL, ANO_FIN_EVAL)]["evento"].sum())
    met = []
    for r in reglas:
        # recontar rank correctamente por (regla, semana)
        met.append({"regla": r,
                    "precision5": round(len(hits[r]) / max(n_sel[r], 1), 4),
                    "cobertura": round(len(hits[r]) / max(n_eventos, 1), 4),
                    "selecciones": n_sel[r]})
    met = pd.DataFrame(met)
    met.to_csv("reportes/evaluacion_priorizacion.csv", index=False)

    elegida = _elegir_regla(met)
    with open("reportes/regla_elegida.txt", "w", encoding="utf-8") as f:
        f.write(elegida)

    sel = pd.DataFrame([x for x in sel_rows if x["regla"] == elegida])
    sel["rank"] = sel.groupby("ord").cumcount() + 1
    base = g.merge(sel[["ord", "ubigeo"]], on=["ord", "ubigeo"], how="inner")
    sel = sel.merge(base[["ord", "ubigeo", "casos_total", "aumento", "pred_t1",
                          "acum", "ma8_prev"]],
                    on=["ord", "ubigeo"], how="left")

    def _motivo(row):
        partes = []
        if pd.notna(row["aumento"]):
            partes.append(f"aumento {row['aumento']:.1f} sobre media 8 sem "
                          f"({row['casos_total']:.0f} casos)")
        if pd.notna(row["pred_t1"]):
            partes.append(f"pronostico {row['pred_t1']:.1f} casos sig. semana")
        if pd.notna(row["ma8_prev"]):
            partes.append(f"acumulados {row['acum']:.0f}")
        else:
            partes.append("datos incompletos")
        return "; ".join(partes)
    sel["motivo"] = sel.apply(_motivo, axis=1)
    sel[["ano", "semana", "ubigeo", "rank", "motivo"]].to_csv(
        "data/gold/priorizacion_elegida.csv", index=False)

    det = met.set_index("regla")
    with open("reportes/evaluacion_priorizacion.md", "w", encoding="utf-8") as f:
        f.write("# Evaluacion de la priorizacion semanal (periodo de prueba 2023-2025)\n\n"
                f"Aumentos relevantes ocurridos en el periodo: **{n_eventos}** "
                "(definicion: casos >= max(5, 2x media movil 8 semanas previas)).\n\n"
                + det.to_markdown()
                + f"\n\n**Regla elegida: {elegida}** (mayor precision@5, desempate por "
                "cobertura y simplicidad).\n"
                "Si la regla con pronostico no supera a la de aumento simple, se usa la "
                "mas simple.\n")

    print(f"[06_priorizacion] eventos={n_eventos} | "
          + " | ".join(f"{r['regla']}: p@5={r['precision5']} cob={r['cobertura']}"
                       for _, r in met.iterrows())
          + f" | elegida={elegida}")


if __name__ == "__main__":
    main()
