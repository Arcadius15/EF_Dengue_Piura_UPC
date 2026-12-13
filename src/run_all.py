# -*- coding: utf-8 -*-
"""Ejecuta el pipeline completo (perfilado -> silver -> gold -> modelos ->
clusters/anomalias -> export Power BI). Punto de entrada de Docker."""
import importlib

PASOS = ["01_perfilado", "02_silver", "03_gold", "04_modelos",
         "05_clusters_anomalias", "06_priorizacion", "07_export_powerbi"]

if __name__ == "__main__":
    for paso in PASOS:
        importlib.import_module(paso).main()
    print("PIPELINE COMPLETO")
