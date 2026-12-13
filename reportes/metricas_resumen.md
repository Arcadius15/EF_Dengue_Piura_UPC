# Comparacion de modelos (WAPE menor es mejor; seleccion por validacion)

| modelo           |   ('MAE', 'prueba') |   ('MAE', 'validacion') |   ('RMSE', 'prueba') |   ('RMSE', 'validacion') |   ('WAPE', 'prueba') |   ('WAPE', 'validacion') |   ('R2', 'prueba') |   ('R2', 'validacion') |
|:-----------------|--------------------:|------------------------:|---------------------:|-------------------------:|---------------------:|-------------------------:|-------------------:|-----------------------:|
| arbol_decision   |              14.49  |                   5.247 |               54.733 |                   10.25  |               0.4644 |                   0.4981 |             0.6713 |                 0.718  |
| knn              |              13.596 |                   5.094 |               41.753 |                    9.902 |               0.4357 |                   0.4835 |             0.8087 |                 0.7368 |
| naive            |              14.946 |                   5.383 |               50.655 |                   10.3   |               0.479  |                   0.5109 |             0.7185 |                 0.7152 |
| naive_estacional |              45.968 |                  10.178 |              127.479 |                   20.838 |               1.4733 |                   0.9661 |            -0.7831 |                -0.1657 |
| random_forest    |              10.237 |                   4.2   |               33.347 |                    8.253 |               0.3281 |                   0.3987 |             0.878  |                 0.8172 |
| svr              |              15.918 |                   4.14  |               76.115 |                    8.181 |               0.5102 |                   0.3929 |             0.3643 |                 0.8203 |

**Modelo seleccionado: svr** (menor WAPE en validacion).
SVR entrenado con submuestra de 20.000 filas (limitacion documentada).
Particion cronologica: entrenamiento 2000-2019, validacion 2020-2022, prueba 2023-2025.
