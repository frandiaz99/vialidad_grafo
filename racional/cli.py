"""Línea de comandos.

    python -m racional plantilla obra.xlsx
    python -m racional importar "carpeta/RACIONAL" -o obra.xlsx
    python -m racional calcular obra.xlsx -o resultados.xlsx
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import clasico, hidrograma
from .core.red import validar
from .io import excel, legacy


def _importar(args) -> int:
    origen = Path(args.origen)
    carpeta = origen if origen.is_dir() else origen.parent
    d = origen if origen.is_file() else carpeta / "D"
    s = Path(args.s) if args.s else (carpeta / "S" if (carpeta / "S").exists() else None)
    if not d.exists():
        print(f"No se encontró el archivo de control D en {carpeta}", file=sys.stderr)
        return 1
    obra = legacy.obra_desde_control(d, s, mtr_de_izq=args.mtr_de_izq)
    excel.escribir_obra(obra, args.o)
    print(f"Obra '{obra.nombre}' ({len(obra.nodos)} nodos) guardada en {args.o}")
    return 0


def _calcular(args) -> int:
    obra = excel.leer_obra(args.obra)
    problemas = validar(obra)
    if problemas:
        print("La red tiene problemas:\n  " + "\n  ".join(problemas), file=sys.stderr)
        return 1
    res_h = hidrograma.calcular(obra)
    res_c = None if args.sin_clasico else clasico.calcular(obra)
    salida = args.o or str(Path(args.obra).with_name(Path(args.obra).stem + "_resultados.xlsx"))
    excel.escribir_resultados(obra, res_h, res_c, salida)
    if args.pdf:
        from .io.pdf import escribir_pdf

        pdf = str(Path(salida).with_suffix(".pdf"))
        escribir_pdf(obra, res_h, pdf)
        print(f"Planillas para imprimir -> {pdf}")
    avisos = [(nid, a) for nid, r in res_h.items() for a in r.avisos]
    print(f"{len(res_h)} nodos calculados -> {salida}")
    for a in obra.avisos:
        print(f"  {a}")
    for nid, a in avisos:
        print(f"  nodo {nid}: {a}")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="racional", description="Método Racional - desagües pluviales")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("plantilla", help="genera una planilla de entrada de ejemplo")
    sp.add_argument("salida")

    sp = sub.add_parser("importar", help="convierte una obra del sistema viejo (archivos D, DATOS, MTR, ...) a Excel")
    sp.add_argument("origen", help="carpeta con el archivo D, o el archivo D")
    sp.add_argument("-s", help="archivo de control S (rótulos y título)")
    sp.add_argument("--mtr-de-izq", action="store_true", help="tomar las conexiones de la columna TRAMO del IZQ")
    sp.add_argument("-o", required=True, help="planilla de salida")

    sp = sub.add_parser("calcular", help="calcula una obra y genera la planilla de resultados")
    sp.add_argument("obra")
    sp.add_argument("-o", help="planilla de resultados")
    sp.add_argument("--sin-clasico", action="store_true", help="no calcular el método clásico")
    sp.add_argument("--pdf", action="store_true", help="generar también las planillas en PDF")

    args = p.parse_args(argv)
    try:
        if args.cmd == "plantilla":
            excel.escribir_obra(excel.plantilla_ejemplo(), args.salida)
            print(f"Plantilla guardada en {args.salida}")
            return 0
        if args.cmd == "importar":
            return _importar(args)
        return _calcular(args)
    except (excel.ErrorPlanilla, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
