"""Comprueba con HTTP real el rechazo de un proyecto sintético incompleto."""
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

p = Path(__file__).resolve().parent
d = json.loads((p / "incompleta.zapata.json").read_bytes())
req = Request("http://127.0.0.1:8014/api/units/rewrite",
              json.dumps({"typology": d["tipologia"], "units": d["peticion"]["units"],
                          "request": d["peticion"]}).encode(),
              {"Content-Type": "application/json"})
try:
    urlopen(req, timeout=15)
    raise AssertionError("El proyecto incompleto no fue rechazado")
except HTTPError as error:
    body = json.loads(error.read())
    assert error.code == 422
    assert any(item["loc"][-2:] == ["soil", "qadm_kPa"] for item in body["detail"])
    report = {"status": error.code, "respuesta": body}
    print(json.dumps(report, ensure_ascii=False))
    (p / "d9_api_real.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
