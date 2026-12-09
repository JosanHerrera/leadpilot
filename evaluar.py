# Script: pasa el "examen" al agente con los casos de evaluacion/casos.json
#
# Uso (en la terminal de VS Code, con el entorno virtual activado):
#   python evaluar.py        -> cada caso se ejecuta 3 veces
#   python evaluar.py 1      -> cada caso se ejecuta 1 vez (prueba rápida)
#
# No toca la base de datos, ni HubSpot, ni envía emails: llama al agente directamente.
import json
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

from langchain_core.callbacks import get_usage_metadata_callback

from app.agente.grafo import agente
from app.config import config
from app.observabilidad import cerrar_langfuse, config_agente

RUTA_CASOS = Path("evaluacion/casos.json")
RUTA_RESULTADOS = Path("evaluacion/resultados.json")
RUTA_INFORME = Path("evaluacion/informe.md")

NOTA_CALIENTE = 70        # la misma frontera que usa el lead routing (≥ 70 → Marta)
PAUSA_SEGUNDOS = 4        # pausa entre ejecuciones para no pasarnos del límite gratuito de Gemini
REINTENTOS = 3            # si Google está saturado (503), tarda demasiado (504) o nos frena (429), reintentamos
ESPERA_REINTENTO = 30     # segundos de espera antes del 1.er reintento (luego 60, 90...)
ERRORES_TEMPORALES = ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "504", "DEADLINE_EXCEEDED", "timed out")


def calcular_coste(uso: dict) -> float:
    """Mismo cálculo que la API: tokens de entrada y salida por su precio."""
    entrada = sum(modelo.get("input_tokens", 0) for modelo in uso.values())
    salida = sum(modelo.get("output_tokens", 0) for modelo in uso.values())
    return (
        entrada * config.precio_entrada_usd_millon / 1_000_000
        + salida * config.precio_salida_usd_millon / 1_000_000
    )


def servicios_encontrados(texto: str) -> list[str]:
    """Saca los títulos de los servicios que encontró el RAG (sin las condiciones generales)."""
    titulos = [linea[3:].strip() for linea in texto.splitlines() if linea.startswith("## ")]
    return [t for t in titulos if t.lower() != "condiciones generales"]


def ejecutar_caso(caso: dict) -> dict:
    """Pasa un caso por el agente y devuelve lo que ha salido."""
    datos = {clave: caso[clave] for clave in ("nombre", "email", "empresa", "mensaje")}

    cronometro = time.perf_counter()
    with get_usage_metadata_callback() as contador:
        resultado = agente.invoke(datos, config=config_agente(f"eval_{caso['id']}", ["evaluacion"]))
    duracion = time.perf_counter() - cronometro

    nota = resultado["puntuacion"].puntuacion
    servicios = servicios_encontrados(resultado["servicios_relevantes"])

    # ¿Ha encontrado el servicio que esperábamos? (None = este caso no lo comprueba)
    esperado = caso["servicio_esperado"]
    acierto_servicio = None if esperado is None else any(esperado in s.lower() for s in servicios)

    return {
        "nota": nota,
        "motivo": resultado["puntuacion"].motivo,
        "nota_en_rango": caso["nota_min"] <= nota <= caso["nota_max"],
        "caliente_correcto": (nota >= NOTA_CALIENTE) == (caso["nota_min"] >= NOTA_CALIENTE),
        "servicios": servicios,
        "acierto_servicio": acierto_servicio,
        "coste_usd": calcular_coste(contador.usage_metadata),
        "duracion_seg": duracion,
    }


def ejecutar_con_reintentos(caso: dict) -> dict:
    """Como ejecutar_caso, pero si Google está saturado espera y lo vuelve a intentar."""
    for intento in range(1, REINTENTOS + 1):
        try:
            ejecucion = ejecutar_caso(caso)
            ejecucion["reintentos"] = intento - 1
            return ejecucion
        except Exception as error:
            temporal = any(codigo in str(error) for codigo in ERRORES_TEMPORALES)
            if not temporal or intento == REINTENTOS:
                raise  # error de verdad, o ya no quedan intentos
            espera = ESPERA_REINTENTO * intento
            print(f"   ⏳ Google saturado, espero {espera} s y lo reintento ({intento}/{REINTENTOS - 1})...")
            time.sleep(espera)


def porcentaje(valores: list[bool]) -> float:
    return 100 * sum(valores) / len(valores) if valores else 0.0


def main() -> None:
    repeticiones = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    casos = json.loads(RUTA_CASOS.read_text(encoding="utf-8"))
    print(f"Evaluando {len(casos)} casos × {repeticiones} repeticiones con {config.llm_modelo}\n")

    resultados = []
    for caso in casos:
        ejecuciones = []
        for intento in range(1, repeticiones + 1):
            try:
                ejecucion = ejecutar_con_reintentos(caso)
                marca = "✅" if ejecucion["nota_en_rango"] else "❌"
                print(f"{marca} {caso['id']:<26} intento {intento}: nota {ejecucion['nota']:>3} "
                      f"(esperado {caso['nota_min']}-{caso['nota_max']})")
            except Exception as error:  # si falla Gemini, lo apuntamos y seguimos
                ejecucion = {"error": str(error)[:200]}
                print(f"⚠️ {caso['id']:<26} intento {intento}: ERROR {ejecucion['error'][:80]}")
            ejecuciones.append(ejecucion)
            time.sleep(PAUSA_SEGUNDOS)

        buenas = [e for e in ejecuciones if "error" not in e]
        notas = [e["nota"] for e in buenas]
        resultados.append({
            "id": caso["id"],
            "descripcion": caso["descripcion"],
            "nota_min": caso["nota_min"],
            "nota_max": caso["nota_max"],
            "notas": notas,
            "variacion": max(notas) - min(notas) if notas else None,  # diferencia entre la nota más alta y la más baja
            "ejecuciones": ejecuciones,
        })

    # ---------- Métricas globales ----------
    todas = [e for r in resultados for e in r["ejecuciones"] if "error" not in e]
    errores = sum(1 for r in resultados for e in r["ejecuciones"] if "error" in e)
    reintentos = sum(e["reintentos"] for e in todas)
    variaciones = [r["variacion"] for r in resultados if r["variacion"] is not None]
    servicios = [e["acierto_servicio"] for e in todas if e["acierto_servicio"] is not None]

    metricas = {
        "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "modelo": config.llm_modelo,
        "casos": len(casos),
        "repeticiones": repeticiones,
        "ejecuciones_ok": len(todas),
        "errores": errores,
        "reintentos": reintentos,
        "acierto_nota_pct": round(porcentaje([e["nota_en_rango"] for e in todas]), 1),
        "acierto_caliente_pct": round(porcentaje([e["caliente_correcto"] for e in todas]), 1),
        "acierto_servicio_pct": round(porcentaje(servicios), 1),
        "variacion_media": round(statistics.mean(variaciones), 1) if variaciones else None,
        "variacion_maxima": max(variaciones) if variaciones else None,
        "coste_medio_usd": round(statistics.mean(e["coste_usd"] for e in todas), 6) if todas else None,
        "tiempo_medio_seg": round(statistics.mean(e["duracion_seg"] for e in todas), 1) if todas else None,
    }

    # ---------- Guardar resultados ----------
    RUTA_RESULTADOS.write_text(
        json.dumps({"metricas": metricas, "casos": resultados}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    lineas = [
        "# Informe de evaluación del agente",
        "",
        f"- Fecha: {metricas['fecha']}  ·  Modelo: `{metricas['modelo']}`",
        f"- {metricas['casos']} casos × {metricas['repeticiones']} repeticiones "
        f"({metricas['ejecuciones_ok']} correctas, {metricas['errores']} con error, "
        f"{metricas['reintentos']} reintentos por saturación de Google)",
        "",
        "| Métrica | Resultado |",
        "|---|---|",
        f"| Nota dentro del rango esperado | {metricas['acierto_nota_pct']} % |",
        f"| Clasificación caliente / no caliente (≥ {NOTA_CALIENTE}) | {metricas['acierto_caliente_pct']} % |",
        f"| RAG encuentra el servicio correcto | {metricas['acierto_servicio_pct']} % |",
        f"| Variación media de la nota (mismo lead) | {metricas['variacion_media']} puntos |",
        f"| Variación máxima | {metricas['variacion_maxima']} puntos |",
        f"| Coste medio por lead | {metricas['coste_medio_usd']} $ |",
        f"| Tiempo medio por lead | {metricas['tiempo_medio_seg']} s |",
        "",
        "## Detalle por caso",
        "",
        "| Caso | Esperado | Notas obtenidas | Variación |",
        "|---|---|---|---|",
    ]
    for r in resultados:
        notas = ", ".join(str(n) for n in r["notas"]) or "error"
        lineas.append(f"| {r['id']} | {r['nota_min']}-{r['nota_max']} | {notas} | {r['variacion']} |")
    RUTA_INFORME.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    # ---------- Resumen en pantalla ----------
    print("\n========== RESULTADO ==========")
    print(f"Nota dentro del rango:       {metricas['acierto_nota_pct']} %")
    print(f"Caliente / no caliente:      {metricas['acierto_caliente_pct']} %")
    print(f"RAG servicio correcto:       {metricas['acierto_servicio_pct']} %")
    print(f"Variación media / máxima:    {metricas['variacion_media']} / {metricas['variacion_maxima']} puntos")
    print(f"Coste medio por lead:        {metricas['coste_medio_usd']} $")
    print(f"Tiempo medio por lead:       {metricas['tiempo_medio_seg']} s")
    print(f"Errores:                     {metricas['errores']}")
    print(f"Reintentos (Google saturado): {metricas['reintentos']}")
    print(f"\nGuardado en {RUTA_INFORME} y {RUTA_RESULTADOS}")
    cerrar_langfuse()  # envía a Langfuse los últimos rastreos antes de terminar


if __name__ == "__main__":
    main()
