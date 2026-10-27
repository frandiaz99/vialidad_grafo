"""Interfaz web (Flask). El servidor no guarda estado: los datos viajan como JSON."""

from __future__ import annotations

import io
import re

from flask import Flask, jsonify, render_template, request, send_file

from ..core import modelo
from ..io import excel

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def create_app() -> Flask:
    app = Flask(__name__)

    @app.errorhandler(ValueError)
    @app.errorhandler(ZeroDivisionError)
    def _error(e):
        return jsonify({"error": str(e) or "Dato inválido"}), 400

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/inicial")
    def inicial():
        return jsonify(modelo.calculo_a_dict(modelo.vacio()))

    @app.get("/api/ejemplo")
    def ejemplo():
        return jsonify(modelo.calculo_a_dict(modelo.ejemplo()))

    def _calculo():
        c = modelo.calculo_desde_dict(request.get_json(force=True))
        return c, modelo.calcular(c)

    @app.post("/api/calcular")
    def calcular():
        c, r = _calculo()
        return jsonify(modelo.resultado_a_dict(c, r))

    @app.post("/api/excel")
    def exportar_excel():
        c, r = _calculo()
        buf = io.BytesIO()
        excel.escribir(c, r, buf)
        buf.seek(0)
        base = re.sub(r"[^\w\- ]", "", c.cuenca.nombre or "").strip() or "cuenca"
        return send_file(buf, mimetype=XLSX, as_attachment=True, download_name=f"Tormenta de diseño {base}.xlsx")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5001)
