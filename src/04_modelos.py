# -*- coding: utf-8 -*-
"""Paso 4 - Prediccion de casos de la semana siguiente (doc: secciones 1.4 y 1.7).

Modelos: base naive, base estacional, arbol de decision, Random Forest, kNN y SVR.
Particion CRONOLOGICA: entrenamiento 2000-2019, validacion 2020-2022, prueba 2023-2025.
Metricas: MAE, RMSE, WAPE, R2 (agregadas y por distrito para el mejor modelo).
SVR se entrena con una submuestra de maximo 20.000 filas de entrenamiento
(limitacion documentada: SVR no escala a la serie completa).
"""
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

FEATURES = ["lag1", "lag2", "lag3", "lag4", "ma4", "var_pct", "sin_sem", "cos_sem", "lag52"]
CORTE_VAL = (2020 - 2000) * 53 + 1   # primera semana de 2020
CORTE_TEST = (2023 - 2000) * 53 + 1  # primera semana de 2023


def _metricas(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    mae = mean_absolute_error(y, p)
    rmse = float(np.sqrt(mean_squared_error(y, p)))
    wape = float(np.abs(y - p).sum() / max(np.abs(y).sum(), 1e-9))
    return mae, rmse, wape, r2_score(y, p)


def main():
    g = pd.read_csv("data/gold/gold_historico_piura.csv", dtype={"ubigeo": str},
                    low_memory=False)
    d = g.dropna(subset=FEATURES + ["casos_t1"]).copy()
    tr = d["ord"] < CORTE_VAL
    va = (d["ord"] >= CORTE_VAL) & (d["ord"] < CORTE_TEST)
    te = d["ord"] >= CORTE_TEST

    X_tr, y_tr = d.loc[tr, FEATURES], d.loc[tr, "casos_t1"]
    X_va, y_va = d.loc[va, FEATURES], d.loc[va, "casos_t1"]
    X_te, y_te = d.loc[te, FEATURES], d.loc[te, "casos_t1"]

    rng = np.random.RandomState(42)
    modelos = {
        "naive": None,
        "naive_estacional": None,
        "arbol_decision": DecisionTreeRegressor(max_depth=6, random_state=42),
        "random_forest": RandomForestRegressor(n_estimators=100, n_jobs=-1, random_state=42),
        "knn": make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=5)),
    }
    # ponytail: SVR rbf no escala a ~180k filas; submuestra de 20k para entrenar
    svr_fit_idx = rng.choice(X_tr.index, size=min(20_000, len(X_tr)), replace=False)
    modelos["svr"] = make_pipeline(StandardScaler(), SVR(kernel="rbf", C=10))

    pred = d.loc[va | te, ["ubigeo", "provincia", "distrito", "ano", "semana",
                           "casos_t1"]].copy()
    pred["particion"] = np.where(d.loc[va | te, "ord"] >= CORTE_TEST, "prueba", "validacion")

    res = []
    for nombre, m in modelos.items():
        if nombre == "naive":
            f_va, f_te = X_va["lag1"], X_te["lag1"]
        elif nombre == "naive_estacional":
            f_va, f_te = X_va["lag52"], X_te["lag52"]
        elif nombre == "svr":
            m.fit(d.loc[svr_fit_idx, FEATURES], d.loc[svr_fit_idx, "casos_t1"])
            f_va, f_te = m.predict(X_va), m.predict(X_te)
        else:
            m.fit(X_tr, y_tr)
            f_va, f_te = m.predict(X_va), m.predict(X_te)
        p_va = np.asarray(f_va, float)
        p_te = np.asarray(f_te, float)
        for part, yy, pp in (("validacion", y_va, p_va), ("prueba", y_te, p_te)):
            mae, rmse, wape, r2 = _metricas(yy, pp)
            res.append({"modelo": nombre, "particion": part,
                        "MAE": round(mae, 3), "RMSE": round(rmse, 3),
                        "WAPE": round(wape, 4), "R2": round(r2, 4)})
        col = f"pred_{nombre}"
        pred.loc[pred["particion"] == "validacion", col] = p_va
        pred.loc[pred["particion"] == "prueba", col] = p_te
        print(f"[04_modelos] {nombre}: prueba MAE={res[-1]['MAE']} WAPE={res[-1]['WAPE']}")

    met = pd.DataFrame(res)
    met.to_csv("reportes/metricas_modelos.csv", index=False)

    val = met[(met["particion"] == "validacion")].set_index("modelo")["WAPE"]
    mejor = val.idxmin()
    pred["modelo"] = mejor
    pred = pred.rename(columns={f"pred_{mejor}": "pred_t1"})
    pred.to_csv("data/gold/predicciones.csv", index=False)

    # Metricas por distrito del mejor modelo (prueba)
    ptest = pred[pred["particion"] == "prueba"]
    por_dis = (ptest.groupby(["ubigeo", "distrito"])
               .apply(lambda x: pd.Series({
                   "n_semanas": len(x),
                   "MAE": mean_absolute_error(x["casos_t1"], x["pred_t1"]),
                   "WAPE": np.abs(x["casos_t1"] - x["pred_t1"]).sum()
                           / max(np.abs(x["casos_t1"]).sum(), 1e-9)}),
                      include_groups=False)
               .reset_index())
    por_dis.to_csv("reportes/metricas_por_distrito.csv", index=False)

    with open("reportes/mejor_modelo.txt", "w", encoding="utf-8") as f:
        f.write(mejor)
    with open("reportes/metricas_resumen.md", "w", encoding="utf-8") as f:
        f.write("# Comparacion de modelos (WAPE menor es mejor; seleccion por validacion)\n\n"
                + met.pivot(index="modelo", columns="particion",
                            values=["MAE", "RMSE", "WAPE", "R2"]).to_markdown()
                + f"\n\n**Modelo seleccionado: {mejor}** (menor WAPE en validacion).\n"
                "SVR entrenado con submuestra de 20.000 filas (limitacion documentada).\n"
                "Particion cronologica: entrenamiento 2000-2019, validacion 2020-2022, prueba 2023-2025.\n")
    print(f"[04_modelos] Mejor modelo (validacion): {mejor} | filas train={tr.sum():,} "
          f"val={va.sum():,} test={te.sum():,}")


if __name__ == "__main__":
    main()
