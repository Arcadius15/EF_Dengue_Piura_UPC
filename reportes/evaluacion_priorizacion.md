# Evaluacion de la priorizacion semanal (periodo de prueba 2023-2025)

Aumentos relevantes ocurridos en el periodo: **661** (definicion: casos >= max(5, 2x media movil 8 semanas previas)).

| regla              |   precision5 |   cobertura |   selecciones |
|:-------------------|-------------:|------------:|--------------:|
| acumulados         |       0.2699 |      0.2103 |           515 |
| aumento            |       0.3748 |      0.292  |           515 |
| aumento_pronostico |       0.3417 |      0.2663 |           515 |

**Regla elegida: aumento** (mayor precision@5, desempate por cobertura y simplicidad).
Si la regla con pronostico no supera a la de aumento simple, se usa la mas simple.
