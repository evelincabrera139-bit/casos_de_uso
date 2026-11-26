"""
casos_de_uso.py
===============
Tres casos de uso que construyen flujos agénticos con `agentes_patrones`.
Ejecutar:  python casos_de_uso.py
"""

import re

from agentes.agentes_patrones import (
    AgenteEspecialista, ContadorMetricas, FlujoAgentico, PlanificacionDirecta,
    PlanificacionPorPasos, Publicador, RegistroEventos,
    analizar_texto, calcular, respuesta_general,
)


def construir_flujo(publicador: Publicador) -> FlujoAgentico:
    """Fábrica común: calculadora -> analista de texto -> agente general."""
    es_calculo = lambda t: bool(re.fullmatch(r"[\d\s+\-*/().;^\n]+", t))
    es_texto = lambda t: t.lower().startswith("analiza:")

    agente_calculo = AgenteEspecialista(
        "AgenteCalculadora", es_calculo, calcular, PlanificacionPorPasos(), publicador)
    agente_texto = AgenteEspecialista(
        "AgenteTexto", es_texto,
        lambda t: analizar_texto(t.split(":", 1)[1].strip()),
        PlanificacionDirecta(), publicador)
    agente_general = AgenteEspecialista(
        "AgenteGeneral", lambda t: True, respuesta_general,
        PlanificacionDirecta(), publicador)   # comodín: acepta todo
    return FlujoAgentico([agente_calculo, agente_texto, agente_general], publicador)


def caso_enrutamiento() -> None:
    """Caso 1 (Chain of Responsibility): cada solicitud llega al agente adecuado."""
    print("\n=== Caso 1: enrutamiento por cadena ===")
    flujo = construir_flujo(Publicador())
    for texto in ["2 + 3 * 4", "analiza: hola mundo agéntico", "¿qué tiempo hace?"]:
        solicitud = flujo.ejecutar(texto)
        print(f"{texto!r} -> {solicitud.atendida_por}: {solicitud.resultados}")


def caso_estrategias() -> None:
    """Caso 2 (Strategy): la misma tarea con dos estrategias de planificación."""
    print("\n=== Caso 2: cambio de estrategia en caliente ===")
    publicador = Publicador()
    flujo = construir_flujo(publicador)
    agente_calculo = flujo._cabeza                       # primer eslabón
    tarea = "1+1; 10/4; 2**3"

    agente_calculo.estrategia = PlanificacionPorPasos()
    print("Por pasos:", flujo.ejecutar(tarea).resultados)

    agente_calculo.estrategia = PlanificacionDirecta()   # cambio de estrategia
    print("Directa  :", flujo.ejecutar(tarea).resultados)   # no es una expresión válida


def caso_observabilidad() -> None:
    """Caso 3 (Observer): registro y métricas sin tocar el código de los agentes."""
    print("\n=== Caso 3: observabilidad con observadores ===")
    publicador = Publicador()
    registro, metricas = RegistroEventos(), ContadorMetricas()
    publicador.suscribir(registro)
    publicador.suscribir(metricas)

    flujo = construir_flujo(publicador)
    flujo.ejecutar("5*5; 1/0")           # el segundo paso provoca un error controlado
    flujo.ejecutar("analiza: probando observadores")

    print("\n".join(registro.lineas))
    print("Métricas:", metricas.conteo)


if __name__ == "__main__":
    caso_enrutamiento()
    caso_estrategias()
    caso_observabilidad()