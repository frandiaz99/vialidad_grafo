"""Interfaz web (Flask). El servidor no guarda estado: la obra viaja como JSON."""

from __future__ import annotations

import io
import re

from flask import Flask, jsonify, render_template, request, send_file

from ..core import clasico, hidrograma
from ..core.hidraulica import ErrorHidraulico
from ..core.red import validar
from ..io import excel, json_io, legacy

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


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
        archivos = [(f.filename or "", f.read()) for f in request.files.getlist("archivos")]
        obra = legacy.obra_desde_subidos(archivos, mtr_de_izq=request.form.get("mtr_de_izq") == "1")
        return jsonify(json_io.obra_a_dict(obra))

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
        return jsonify(json_io.resultados_a_dict(obra, hidrograma.calcular(obra), clasico.calcular(obra)))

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
        excel.escribir_resultados(obra, hidrograma.calcular(obra), clasico.calcular(obra), buf)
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
