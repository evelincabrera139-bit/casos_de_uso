"""
test_patrones.py
================
Pruebas unitarias de los tres patrones.  Ejecutar:  python -m unittest -v
"""

import unittest

from agentes.agentes_patrones import (
    ContadorMetricas, PlanificacionDirecta, PlanificacionPorPasos,
    Publicador, RegistroEventos, calcular, FlujoAgentico, AgenteEspecialista,
)
from agentes.casos_de_uso import construir_flujo


class PruebasStrategy(unittest.TestCase):
    def test_directa_devuelve_un_paso(self):
        self.assertEqual(PlanificacionDirecta().planificar(" 1+1 "), ["1+1"])

    def test_por_pasos_divide_y_limpia(self):
        self.assertEqual(PlanificacionPorPasos().planificar("1+1; ;2*2\n3"),
                         ["1+1", "2*2", "3"])

    def test_cambio_de_estrategia_en_caliente(self):
        flujo = construir_flujo(Publicador())
        agente = flujo._cabeza
        self.assertEqual(flujo.ejecutar("1+1;2+2").resultados, ["2", "4"])
        agente.estrategia = PlanificacionDirecta()
        self.assertTrue(flujo.ejecutar("1+1;2+2").resultados[0].startswith("ERROR"))


class PruebasObserver(unittest.TestCase):
    def test_observadores_reciben_eventos(self):
        pub = Publicador()
        registro, metricas = RegistroEventos(), ContadorMetricas()
        pub.suscribir(registro)
        pub.suscribir(metricas)
        construir_flujo(pub).ejecutar("2*3")
        self.assertEqual(metricas.conteo["inicio"], 1)
        self.assertEqual(metricas.conteo["fin"], 1)
        self.assertTrue(any("resultado=6" in l for l in registro.lineas))

    def test_desuscribir_detiene_notificaciones(self):
        pub = Publicador()
        metricas = ContadorMetricas()
        pub.suscribir(metricas)
        pub.desuscribir(metricas)
        construir_flujo(pub).ejecutar("1+1")
        self.assertEqual(metricas.conteo, {})

    def test_error_se_notifica_sin_romper_el_flujo(self):
        pub = Publicador()
        metricas = ContadorMetricas()
        pub.suscribir(metricas)
        sol = construir_flujo(pub).ejecutar("1/0; 2+2")
        self.assertEqual(metricas.conteo["error"], 1)
        self.assertEqual(sol.resultados[1], "4")


class PruebasCadena(unittest.TestCase):
    def setUp(self):
        self.flujo = construir_flujo(Publicador())

    def test_enruta_a_calculadora(self):
        self.assertEqual(self.flujo.ejecutar("2 + 3 * 4").atendida_por, "AgenteCalculadora")

    def test_enruta_a_texto(self):
        sol = self.flujo.ejecutar("analiza: hola mundo")
        self.assertEqual(sol.atendida_por, "AgenteTexto")
        self.assertIn("2 palabras", sol.resultados[0])

    def test_cae_al_agente_general(self):
        self.assertEqual(self.flujo.ejecutar("hola").atendida_por, "AgenteGeneral")

    def test_sin_agente_competente_lanza_error(self):
        pub = Publicador()
        solo_texto = AgenteEspecialista(
            "Solo", lambda t: False, str, PlanificacionDirecta(), pub)
        with self.assertRaises(LookupError):
            FlujoAgentico([solo_texto], pub).ejecutar("x")

    def test_flujo_sin_agentes_falla(self):
        with self.assertRaises(ValueError):
            FlujoAgentico([], Publicador())


class PruebasHerramientas(unittest.TestCase):
    def test_calcular_seguro(self):
        self.assertEqual(calcular("2**3"), "8")
        with self.assertRaises(ValueError):
            calcular("__import__('os')")   # nunca debe ejecutarse código arbitrario


if __name__ == "__main__":
    unittest.main()