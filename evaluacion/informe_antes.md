# Informe de evaluación del agente

- Fecha: 2026-12-09 18:25  ·  Modelo: `gemini-flash-lite-latest`
- 10 casos × 3 repeticiones (25 correctas, 5 con error, 8 reintentos por saturación de Google)

| Métrica | Resultado |
|---|---|
| Nota dentro del rango esperado | 76.0 % |
| Clasificación caliente / no caliente (≥ 70) | 84.0 % |
| RAG encuentra el servicio correcto | 100.0 % |
| Variación media de la nota (mismo lead) | 1.5 puntos |
| Variación máxima | 10 puntos |
| Coste medio por lead | 0.000741 $ |
| Tiempo medio por lead | 13.3 s |

## Detalle por caso

| Caso | Esperado | Notas obtenidas | Variación |
|---|---|---|---|
| caliente_migracion | 70-100 | 100, 100 | 0 |
| caliente_ciberseguridad | 70-100 | 95 | 0 |
| caliente_desarrollo | 70-100 | 95, 95, 95 | 0 |
| medio_soporte | 40-69 | 75, 75, 85 | 10 |
| medio_automatizacion | 35-69 | 70, 65 | 5 |
| medio_vago | 20-60 | 65, 65 | 0 |
| frio_estudiante | 0-30 | 0, 0, 0 | 0 |
| frio_spam | 0-15 | 0, 0, 0 | 0 |
| frio_fuera_catalogo | 0-35 | 15, 15, 15 | 0 |
| frio_particular | 0-25 | 0, 0, 0 | 0 |
