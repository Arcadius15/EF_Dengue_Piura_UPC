# Comparacion de modelos (WAPE menor es mejor; seleccion por validacion)

| modelo           |   ('MAE', 'prueba') |   ('MAE', 'validacion') |   ('RMSE', 'prueba') |   ('RMSE', 'validacion') |   ('WAPE', 'prueba') |   ('WAPE', 'validacion') |   ('R2', 'prueba') |   ('R2', 'validacion') |
|:-----------------|--------------------:|------------------------:|---------------------:|-------------------------:|---------------------:|-------------------------:|-------------------:|-----------------------:|
| arbol_decision   |               5.429 |                   1.072 |               33.656 |                    5.724 |               0.4727 |                   0.64   |             0.6786 |                 0.5167 |
| knn              |               4.853 |                   0.912 |               25.252 |                    3.755 |               0.4226 |                   0.544  |             0.8191 |                 0.792  |
| naive            |               5.593 |                   0.943 |               30.516 |                    4.096 |               0.487  |                   0.5628 |             0.7358 |                 0.7525 |
| naive_estacional |              18.784 |                   1.695 |               78.057 |                    8.044 |               1.6356 |                   1.0114 |            -0.7287 |                 0.0456 |
| random_forest    |               3.959 |                   0.825 |               20.828 |                    3.515 |               0.3447 |                   0.4924 |             0.8769 |                 0.8177 |
| svr              |               7.974 |                   0.855 |               54.234 |                    3.703 |               0.6943 |                   0.51   |             0.1655 |                 0.7977 |

**Modelo seleccionado: random_forest** (menor WAPE en validacion).
SVR entrenado con submuestra de 20.000 filas (limitacion documentada).
Particion cronologica: entrenamiento 2000-2019, validacion 2020-2022, prueba 2023-2025.
