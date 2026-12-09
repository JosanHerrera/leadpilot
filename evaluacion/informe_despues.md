# Informe de evaluación del agente

- Fecha: 2026-12-09 18:50  ·  Modelo: `gemini-flash-lite-latest`
- 10 casos × 3 repeticiones (29 correctas, 1 con error, 13 reintentos por saturación de Google)

| Métrica | Resultado |
|---|---|
| Nota dentro del rango esperado | 100.0 % |
| Clasificación caliente / no caliente (≥ 70) | 100.0 % |
| RAG encuentra el servicio correcto | 100.0 % |
| Variación media de la nota (mismo lead) | 2.5 puntos |
| Variación máxima | 10 puntos |
| Coste medio por lead | 0.000801 $ |
| Tiempo medio por lead | 12.2 s |

## Detalle por caso

| Caso | Esperado | Notas obtenidas | Variación |
|---|---|---|---|
| caliente_migracion | 70-100 | 95, 95 | 0 |
| caliente_ciberseguridad | 70-100 | 90, 90, 90 | 0 |
| caliente_desarrollo | 70-100 | 85, 90, 85 | 5 |
| medio_soporte | 40-69 | 45, 50, 45 | 5 |
| medio_automatizacion | 35-69 | 45, 45, 45 | 0 |
| medio_vago | 20-60 | 25, 25, 25 | 0 |
| frio_estudiante | 0-30 | 10, 10, 10 | 0 |
| frio_spam | 0-15 | 0, 5, 0 | 5 |
| frio_fuera_catalogo | 0-35 | 10, 10, 10 | 0 |
| frio_particular | 0-25 | 10, 0, 10 | 10 |
