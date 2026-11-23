"""b01cc y b02cc como combinada (L/B <= 10), con las combinaciones del expediente y suelo BRUTO."""
import json
import sys

sys.path.insert(0, "D:/Programa diseño de zapata")
sys.path.insert(0, "C:/Users/ACER/AppData/Local/Temp/claude/9ceccb97a2895296/17ee09b3-e3fa-41b7-a6db-61799b0fa8ca/scratchpad/eval")
from fastapi.testclient import TestClient

import run_tablazo as rt
from api.server import app

E = "C:/Users/ACER/AppData/Local/Temp/claude/9ceccb97a2895296/17ee09b3-e3fa-41b7-a6db-61799b0fa8ca/scratchpad/eval"


def main():
    datos = json.load(open(E + "/tablazo.json", encoding="utf-8"))
    cli = TestClient(app)
    out = {}
    for k in ("b01cc", "b02cc"):
        req = rt.peticion(datos[k], "exp", "buscar")
        req.pop("strip")
        req["columns"] = [c for c in req["columns"] if c.get("element_type") != "APOYO_SIN_SECCION"]
        req["search"].update(width_min_m=2.1, width_max_m=3.2, width_step_m=0.1)
        r = cli.post("/api/design-combined", json=req)
        out[k] = dict(status=r.status_code, body=r.json())
        print(k, r.status_code, flush=True)
    json.dump(out, open(E + "/tablazo_combinada.json", "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
