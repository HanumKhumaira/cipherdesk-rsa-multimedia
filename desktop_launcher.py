"""Desktop window for the existing RSA Multimedia Web dashboard.

Place this file beside server.py inside RSA_Multimedia_Web_Pastel.
Requires flask, cryptography, pywebview.
Runs a local-only WSGI server on an available loopback port.
"""
from __future__ import annotations

import threading

from werkzeug.serving import make_server

from server import APP


def main() -> None:
    try:
        import webview
    except ImportError as exc:
        raise SystemExit('pywebview belum terpasang. Jalankan: python -m pip install pywebview') from exc

    # Port 0 asks Windows to allocate a currently available ephemeral port.
    server = make_server('127.0.0.1', 0, APP, threaded=True)
    address = f'http://127.0.0.1:{server.server_port}'
    worker = threading.Thread(target=server.serve_forever, name='rsa-local-server', daemon=True)
    worker.start()

    try:
        webview.create_window(
            'RSA Multimedia Security | Desktop',
            address,
            width=1240,
            height=830,
            min_size=(980, 650),
            background_color='#F8F4ED',
            text_select=True,
        )
        webview.start(debug=False)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=3)


if __name__ == '__main__':
    main()
