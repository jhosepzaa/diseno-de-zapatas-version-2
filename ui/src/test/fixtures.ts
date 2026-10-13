/**
 * Respuestas REALES del motor capturadas con `ui/scripts/capturar_fixtures.py`.
 * Cada archivo lleva su procedencia (commit, versión de la API, fecha, endpoint y origen
 * de la petición). No se editan a mano: si el motor cambia, se regeneran.
 */
import type {
  BeamDesignRequest,
  BeamDesignResponse,
  CombinedDesignRequest,
  CombinedDesignResponse,
  ConnectedDesignRequest,
  ConnectedDesignResponse,
  DesignRequest,
  DesignResponse,
  ReferenceData,
} from "../lib/api";
import type { CatalogoTipologias } from "../lib/catalogo";
import aisladaJson from "./fixtures/aislada.json";
import combinadaJson from "./fixtures/combinada.json";
import conectadaJson from "./fixtures/conectada.json";
import vigaJson from "./fixtures/viga.json";
import catalogoJson from "./fixtures/catalogo.json";
import referenciaJson from "./fixtures/referencia.json";

export interface Procedencia {
  commit: string;
  api_version: string;
  capturado_en: string;
  endpoint: string;
  origen_de_la_peticion: string;
}

interface Captura<Q, R> { _procedencia: Procedencia; peticion: Q; respuesta: R }

const como = <Q, R>(j: unknown) => j as Captura<Q, R>;

export const aislada = como<DesignRequest, DesignResponse>(aisladaJson);
export const combinada = como<CombinedDesignRequest, CombinedDesignResponse>(combinadaJson);
export const conectada = como<ConnectedDesignRequest, ConnectedDesignResponse>(conectadaJson);
export const viga = como<BeamDesignRequest, BeamDesignResponse>(vigaJson);
export const catalogo = como<null, CatalogoTipologias>(catalogoJson);
export const referencia = como<null, ReferenceData>(referenciaJson);
