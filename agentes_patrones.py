"""
agentes_patrones.py
===================
Mini-framework agéntico que combina TRES patrones de diseño:

1. STRATEGY (Estrategia)
   Cada agente decide *cómo planificar* una tarea intercambiando estrategias
   (directa, descomposición en pasos...) sin cambiar su código.

2. OBSERVER (Observador)
   Los agentes publican eventos ("inicio", "paso", "fin"...) y cualquier
   observador (registro, métricas...) se suscribe sin acoplarse a ellos.

3. CHAIN OF RESPONSIBILITY (Cadena de responsabilidad)
   Los agentes especialistas se encadenan: cada uno intenta resolver la
   solicitud y, si no puede, se la pasa al siguiente.

Sin dependencias externas: las "herramientas" son funciones Python normales,
de modo que el flujo se puede probar de forma determinista.
"""

import ast
import operator
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Callable, List, Optional


# ---------------------------------------------------------------------------
# Modelo de datos
# ---------------------------------------------------------------------------
@dataclass
class Solicitud:
    """Petición que viaja por la cadena de agentes."""
    texto: str                                            # Lo que pide el usuario
    resultados: List[str] = field(default_factory=list)   # Resultado de cada paso
    atendida_por: Optional[str] = None                    # Nombre del agente que la resolvió


# ---------------------------------------------------------------------------
# PATRÓN OBSERVER
# ---------------------------------------------------------------------------
class Observador(ABC):
    """Interfaz que deben implementar todos los observadores."""

    @abstractmethod
    def actualizar(self, evento: str, datos: dict) -> None:
        """Se invoca cada vez que el publicador emite un evento."""


class Publicador:
    """Sujeto observable: mantiene suscriptores y les notifica eventos."""

    def __init__(self) -> None:
        self._observadores: List[Observador] = []

    def suscribir(self, observador: Observador) -> None:
        """Añade un observador (evita duplicados)."""
        if observador not in self._observadores:
            self._observadores.append(observador)

    def desuscribir(self, observador: Observador) -> None:
        """Elimina un observador si estaba suscrito."""
        if observador in self._observadores:
            self._observadores.remove(observador)

    def notificar(self, evento: str, **datos) -> None:
        """Envía el evento a todos los observadores suscritos."""
        for observador in list(self._observadores):
            observador.actualizar(evento, datos)


class RegistroEventos(Observador):
    """Observador concreto: guarda un historial legible de los eventos."""

    def __init__(self) -> None:
        self.lineas: List[str] = []

    def actualizar(self, evento: str, datos: dict) -> None:
        detalle = ", ".join(f"{k}={v}" for k, v in datos.items())
        self.lineas.append(f"[{evento}] {detalle}")


class ContadorMetricas(Observador):
    """Observador concreto: cuenta cuántas veces ocurre cada evento."""

    def __init__(self) -> None:
        self.conteo: dict = {}

    def actualizar(self, evento: str, datos: dict) -> None:
        self.conteo[evento] = self.conteo.get(evento, 0) + 1


# ---------------------------------------------------------------------------
# PATRÓN STRATEGY
# ---------------------------------------------------------------------------
class EstrategiaPlanificacion(ABC):
    """Define cómo se convierte una solicitud en una lista de pasos."""

    @abstractmethod
    def planificar(self, texto: str) -> List[str]:
        """Devuelve la lista de pasos a ejecutar."""


class PlanificacionDirecta(EstrategiaPlanificacion):
    """Un único paso: se ejecuta el texto completo tal cual."""

    def planificar(self, texto: str) -> List[str]:
        return [texto.strip()]


class PlanificacionPorPasos(EstrategiaPlanificacion):
    """Descompone la tarea en varios pasos separados por ';' o saltos de línea."""

    def planificar(self, texto: str) -> List[str]:
        pasos = re.split(r"[;\n]", texto)
        return [p.strip() for p in pasos if p.strip()]  # descarta vacíos


# ---------------------------------------------------------------------------
# PATRÓN CHAIN OF RESPONSIBILITY
# ---------------------------------------------------------------------------
class ManejadorAgente(ABC):
    """Eslabón de la cadena: resuelve la solicitud o la delega al siguiente."""

    def __init__(self) -> None:
        self._siguiente: Optional["ManejadorAgente"] = None

    def establecer_siguiente(self, siguiente: "ManejadorAgente") -> "ManejadorAgente":
        """Enlaza el siguiente eslabón y lo devuelve (permite encadenar)."""
        self._siguiente = siguiente
        return siguiente

    def manejar(self, solicitud: Solicitud) -> Solicitud:
        """Si puede, procesa; si no, delega. Sin nadie que pueda -> error."""
        if self.puede_manejar(solicitud):
            return self.procesar(solicitud)
        if self._siguiente is not None:
            return self._siguiente.manejar(solicitud)
        raise LookupError(f"Ningún agente puede atender: '{solicitud.texto}'")

    @abstractmethod
    def puede_manejar(self, solicitud: Solicitud) -> bool:
        """Indica si este agente es competente para la solicitud."""

    @abstractmethod
    def procesar(self, solicitud: Solicitud) -> Solicitud:
        """Resuelve la solicitud."""


class AgenteEspecialista(ManejadorAgente):
    """
    Agente genérico que une los tres patrones:
    - es un eslabón de la cadena (Chain of Responsibility),
    - planifica con una estrategia intercambiable (Strategy),
    - emite eventos a través de un publicador (Observer).
    """

    def __init__(
        self,
        nombre: str,
        criterio: Callable[[str], bool],
        herramienta: Callable[[str], str],
        estrategia: EstrategiaPlanificacion,
        publicador: Publicador,
    ) -> None:
        super().__init__()
        self.nombre = nombre
        self._criterio = criterio          # ¿me corresponde esta solicitud?
        self._herramienta = herramienta    # la "habilidad" del agente
        self.estrategia = estrategia       # se puede cambiar en caliente
        self._publicador = publicador

    def puede_manejar(self, solicitud: Solicitud) -> bool:
        return self._criterio(solicitud.texto)

    def procesar(self, solicitud: Solicitud) -> Solicitud:
        self._publicador.notificar("inicio", agente=self.nombre, texto=solicitud.texto)
        pasos = self.estrategia.planificar(solicitud.texto)        # Strategy
        for numero, paso in enumerate(pasos, start=1):
            try:
                resultado = self._herramienta(paso)
            except Exception as error:  # un fallo no debe romper el flujo
                resultado = f"ERROR: {error}"
                self._publicador.notificar("error", agente=self.nombre, paso=paso)
            solicitud.resultados.append(resultado)
            self._publicador.notificar(
                "paso", agente=self.nombre, numero=numero, paso=paso, resultado=resultado
            )
        solicitud.atendida_por = self.nombre
        self._publicador.notificar("fin", agente=self.nombre, pasos=len(pasos))
        return solicitud


class FlujoAgentico:
    """
    Constructor del flujo: recibe agentes en orden de prioridad, los enlaza
    en cadena y expone un único punto de entrada: `ejecutar`.
    """

    def __init__(self, agentes: List[AgenteEspecialista], publicador: Publicador) -> None:
        if not agentes:
            raise ValueError("Se necesita al menos un agente.")
        self.publicador = publicador
        self._cabeza = agentes[0]
        actual = self._cabeza
        for agente in agentes[1:]:
            actual = actual.establecer_siguiente(agente)

    def ejecutar(self, texto: str) -> Solicitud:
        """Lanza una solicitud por la cadena y devuelve el resultado."""
        self.publicador.notificar("solicitud", texto=texto)
        return self._cabeza.manejar(Solicitud(texto=texto))


# ---------------------------------------------------------------------------
# Herramientas reutilizables
# ---------------------------------------------------------------------------
_OPERADORES = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg,
}


def calcular(expresion: str) -> str:
    """Evalúa una expresión aritmética de forma SEGURA (sin usar eval)."""
    def evaluar(nodo):
        if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
            return nodo.value
        if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPERADORES:
            return _OPERADORES[type(nodo.op)](evaluar(nodo.left), evaluar(nodo.right))
        if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in _OPERADORES:
            return _OPERADORES[type(nodo.op)](evaluar(nodo.operand))
        raise ValueError("expresión no permitida")
    valor = evaluar(ast.parse(expresion, mode="eval").body)
    return str(valor)


def analizar_texto(texto: str) -> str:
    """Devuelve el número de palabras y el texto en mayúsculas."""
    return f"{len(texto.split())} palabras | {texto.upper()}"


def respuesta_general(texto: str) -> str:
    """Agente comodín: respuesta genérica cuando nadie más es competente."""
    return f"No tengo herramienta específica para: '{texto}'"