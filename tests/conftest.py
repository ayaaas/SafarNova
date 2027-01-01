"""Serveur MCP de test, démarré une seule fois et partagé par les tests MCP et agent."""
import socket
import threading
import time

import pytest
import uvicorn

from mcp_server import server


@pytest.fixture(scope="session")
def url_mcp():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    serveur = uvicorn.Server(uvicorn.Config(server.mcp.streamable_http_app(), host="127.0.0.1", port=port,
                                            log_level="warning"))
    fil = threading.Thread(target=serveur.run, daemon=True)
    fil.start()
    limite = time.time() + 15
    while not serveur.started:
        assert fil.is_alive() and time.time() < limite, "Le serveur MCP ne démarre pas"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}/mcp"
    serveur.should_exit = True
    fil.join(timeout=5)
