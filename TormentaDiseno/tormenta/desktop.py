"""Aplicación de escritorio (TormentaDiseno.exe): levanta la web localmente y la abre en una ventana.

Si la ventana nativa no está disponible (falta WebView2), abre el navegador predeterminado.
"""

from __future__ import annotations

import socket
import sys
import threading
import webbrowser


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> None:
    from waitress import create_server

    from tormenta.web.app import create_app

    puerto = _puerto_libre()
    servidor = create_server(create_app(), host="127.0.0.1", port=puerto, threads=4)
    threading.Thread(target=servidor.run, daemon=True).start()
    url = f"http://127.0.0.1:{puerto}/"

    try:
        import webview

        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.create_window("Tormenta de Diseño", url, width=1300, height=860, min_size=(800, 600))
        webview.start()
    except Exception as e:  # sin WebView2: usar el navegador
        print(f"No se pudo abrir la ventana ({e}); se abre el navegador en {url}")
        webbrowser.open(url)
        print("Cerrá esta ventana para terminar.")
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
    servidor.close()
    sys.exit(0)


if __name__ == "__main__":
    main()
