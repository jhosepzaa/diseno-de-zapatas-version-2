/**
 * Criterio de orden de las alternativas aceptadas (2026-10-27). Lo aplica el motor
 * (`engine/optimization/ordering.py`); aquí solo se dice en pantalla. Los pesos de
 * optimización se retiraron: la preferencia la evaluará el agente de proyecto.
 */
export const NOTA_ORDEN =
  "Ordenadas por menor volumen de concreto; si empatan, por menor masa de acero. " +
  "La primera es la recomendada. Ordenar no aprueba: el estado de cada una es el que manda.";
