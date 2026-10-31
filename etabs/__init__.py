"""Lector de ETABS (C1, DI-7, DI-9, DI-10). Sin IA.

Versión soportada hoy: ETABS 22, por decisión del proyectista (2026-10-29: «todavía no usemos
ETABS 2016»). Vías: tablas exportadas (primera, DI-7) y la API, que en ETABS 22 es .NET
(`ETABSv1.dll`) y se usa desde Python con `pythonnet`; la vía COM clásica (`comtypes`) no
sirve en ETABS 22, que no trae biblioteca de tipos.
"""
