"""Interfaz web (Flask). El servidor no guarda estado: la obra viaja como JSON."""

from __future__ import annotations

import io
import re
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

from ..core import hidrograma
from ..core.hidraulica import ErrorHidraulico
from ..core.red import validar
from ..io import excel, json_io, legacy

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Nombre del archivo viejo -> rol (se reconoce por el prefijo, sin extensión)
_ROLES = [
    ("datos", r"^(DATOS|DTS)"),
    ("mtr", r"^MTR"),
    ("lluvia", r"^LLUVIA"),
    ("izq", r"^IZQ"),
    ("ttl", r"^TTL"),
    ("prt", r"^PRT"),
]


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

    @app.errorhandler(excel.ErrorPlanilla)
    @app.errorhandler(ValueError)
    @app.errorhandler(ErrorHidraulico)
    def _error(e):
        return jsonify({"error": str(e)}), 400

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/constantes")
    def constantes():
        from ..core.constantes import CONSTANTES

        return jsonify([{"nombre": n, "valor": v, "unidad": u, "origen": o} for n, v, u, o in CONSTANTES])

    @app.get("/api/plantilla")
    def plantilla():
        return jsonify(json_io.obra_a_dict(excel.plantilla_ejemplo()))

    @app.post("/api/importar")
    def importar():
        f = request.files.get("archivo")
        if f is None:
            raise ValueError("No se recibió ningún archivo")
        obra = excel.leer_obra(io.BytesIO(f.read()))
        return jsonify(json_io.obra_a_dict(obra))

    @app.post("/api/importar-legacy")
    def importar_legacy():
        archivos = request.files.getlist("archivos")
        if not archivos:
            raise ValueError("No se recibieron archivos")
        with tempfile.TemporaryDirectory() as tmp:
            rutas: dict[str, Path] = {}
            lluvias: list[Path] = []
            control = None
            for f in archivos:
                nombre = Path(f.filename or "").name
                if re.match(r"^LLUVIA", nombre.upper()):  # todas las recurrencias
                    destino = Path(tmp) / f"lluvia_{nombre}"
                    f.save(destino)
                    lluvias.append(destino)
                    continue
                if re.fullmatch(r"D\d*", nombre.upper()):  # archivo de control de RACIONAL.EXE
                    control = Path(tmp) / f"control_{nombre}"
                    f.save(control)
                    continue
                for rol, patron in _ROLES:
                    if re.match(patron, nombre.upper()) and rol not in rutas:
                        rutas[rol] = Path(tmp) / f"{rol}_{nombre}"
                        f.save(rutas[rol])
                        break
            faltan = [n for r, n in (("datos", "DATOS"),) if r not in rutas] + ([] if lluvias else ["LLUVIA…"])
            if faltan:
                raise ValueError("Faltan los archivos: " + ", ".join(faltan))
            # La lluvia con la que se calcula: la que indica el archivo D; si no, la de menor recurrencia
            lluvias.sort(key=lambda x: legacy._numero(legacy.nombre_curva(x)))
            principal = lluvias[0]
            if control is not None:
                nombre_d = (legacy.lluvia_de_control(control) or "").upper()
                principal = next((x for x in lluvias if x.name.upper() == f"LLUVIA_{nombre_d}"), principal)
            mtr_de_izq = request.form.get("mtr_de_izq") == "1" or "mtr" not in rutas
            if mtr_de_izq and "izq" not in rutas:
                raise ValueError("Falta el archivo MTR (o IZQ con la columna de tramos)")
            obra = legacy.obra_desde_archivos(
                rutas["datos"], mtr=rutas.get("mtr"), lluvia=principal, izq=rutas.get("izq"),
                ttl=rutas.get("ttl"), prt=rutas.get("prt"), mtr_de_izq=mtr_de_izq,
                lluvias_extra=[x for x in lluvias if x != principal],
            )
            datos = json_io.obra_a_dict(obra)
            if "prt" in rutas and not validar(obra):
                datos["verificacion"] = legacy.verificar_contra_prt(obra, hidrograma.calcular(obra), rutas["prt"])
        return jsonify(datos)

    def _obra_de_request():
        obra = json_io.obra_desde_dict(request.get_json(force=True))
        if obra.lluvia is None:
            raise ValueError("Falta la curva de lluvia")
        if not obra.nodos:
            raise ValueError("La obra no tiene nodos")
        problemas = validar(obra)
        if problemas:
            raise ValueError("; ".join(problemas))
        return obra

    @app.post("/api/calcular")
    def calcular():
        obra = _obra_de_request()
        return jsonify(json_io.resultados_a_dict(obra, hidrograma.calcular(obra)))

    def _nombre(obra, sufijo):
        base = re.sub(r"[^\w\- ]", "", obra.nombre or "obra").strip() or "obra"
        return f"{base}{sufijo}.xlsx"

    @app.post("/api/exportar/obra")
    def exportar_obra():
        obra = json_io.obra_desde_dict(request.get_json(force=True))
        buf = io.BytesIO()
        excel.escribir_obra(obra, buf)
        buf.seek(0)
        return send_file(buf, mimetype=XLSX, as_attachment=True, download_name=_nombre(obra, ""))

    @app.post("/api/exportar/resultados")
    def exportar_resultados():
        obra = _obra_de_request()
        buf = io.BytesIO()
        excel.escribir_resultados(obra, hidrograma.calcular(obra), buf)
        buf.seek(0)
        return send_file(buf, mimetype=XLSX, as_attachment=True, download_name=_nombre(obra, "_resultados"))

    @app.post("/api/exportar/pdf")
    def exportar_pdf():
        from ..io.pdf import escribir_pdf

        obra = _obra_de_request()
        buf = io.BytesIO()
        escribir_pdf(obra, hidrograma.calcular(obra), buf)
        buf.seek(0)
        return send_file(buf, mimetype="application/pdf", as_attachment=True,
                         download_name=_nombre(obra, "_planillas")[:-5] + ".pdf")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
