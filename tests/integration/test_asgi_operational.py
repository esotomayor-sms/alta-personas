# Spec: FEAT-000 | Req: REQ-01.8, REQ-01.11, REQ-01.13 | ASGI operational integration test
"""Prueba operativa del comando ASGI versionado."""

from __future__ import annotations

import socket
import sqlite3
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path

import httpx
import pytest


@pytest.mark.req("FEAT-000:REQ-01.13")
def test_comando_uvicorn_sirve_sin_logs_de_acceso_ni_telemetria_externa(tmp_path: Path) -> None:
    """El comando documentado inicia Uvicorn sin registrar entradas de clientes."""
    root = Path(__file__).resolve().parents[2]
    documentation = (root / "docs" / "uvicorn-command.md").read_text(encoding="utf-8")
    assert "uvicorn alta_personas.main:app --no-access-log" in documentation
    assert "telemetría externa" in documentation

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]

    command = [
        sys.executable,
        "-m",
        "uvicorn",
        "alta_personas.main:app",
        "--no-access-log",
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
    ]
    environment = {
        "AP_DATABASE_URL": f"sqlite:///{tmp_path / 'operational.sqlite3'}",
        "PYTHONPATH": str(root / "src"),
    }
    process = subprocess.Popen(
        command,
        cwd=root,
        env=environment,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    base_url = f"http://127.0.0.1:{port}"
    try:
        with httpx.Client(base_url=base_url, timeout=0.2) as client:
            deadline = time.monotonic() + 10
            while True:
                try:
                    response = client.get("/")
                except httpx.ConnectError:
                    if time.monotonic() >= deadline:
                        pytest.fail("Uvicorn no quedó listo a tiempo")
                    time.sleep(0.05)
                    continue
                assert response.status_code == 404
                break

            alta = client.post(
                "/personas",
                json={
                    "nombre": "MarcadorCuerpoASGI",
                    "apellido": "Operacion",
                    "tipo_documento": "DNI",
                    "numero_documento": "15151515",
                    "fecha_nacimiento": "1990-01-01",
                },
                headers={"Content-Type": "application/json"},
            )
            assert alta.status_code == 201

            con_query = client.post(
                "/personas?marcador=MarcadorQueryASGI",
                json={
                    "nombre": "MarcadorCuerpoASGI",
                    "apellido": "Operacion",
                    "tipo_documento": "DNI",
                    "numero_documento": "15151515",
                    "fecha_nacimiento": "1990-01-01",
                },
                headers={"Content-Type": "application/json"},
            )
            assert con_query.status_code == 422
    finally:
        process.terminate()
        with suppress(subprocess.TimeoutExpired):
            process.wait(timeout=10)
        if process.poll() is None:
            process.kill()

    output, _ = process.communicate(timeout=10)
    assert "MarcadorCuerpoASGI" not in output
    assert "MarcadorQueryASGI" not in output
    assert '"POST /personas' not in output


@pytest.mark.req("FEAT-000:REQ-01.8")
@pytest.mark.req("FEAT-000:REQ-01.11")
def test_500_bajo_uvicorn_no_registra_traceback_ni_mensaje(tmp_path: Path) -> None:
    """GATE2-ATTEMPT5-AGY-SEC-001: un 500 real bajo Uvicorn no deja traceback en su salida."""
    root = Path(__file__).resolve().parents[2]
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base = tmp_path / "operational-500.sqlite3"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "alta_personas.main:app",
            "--no-access-log",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=root,
        env={"AP_DATABASE_URL": f"sqlite:///{base}", "PYTHONPATH": str(root / "src")},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=2) as client:
            deadline = time.monotonic() + 10
            while True:
                try:
                    client.get("/")
                    break
                except httpx.ConnectError:
                    if time.monotonic() >= deadline:
                        pytest.fail("Uvicorn no quedó listo a tiempo")
                    time.sleep(0.05)
            # Falla de infraestructura después de iniciar: la tabla desaparece.
            with sqlite3.connect(base) as conexion:
                conexion.execute("DROP TABLE personas")
            response = client.post(
                "/personas",
                json={
                    "nombre": "MarcadorCuerpo500",
                    "apellido": "Operacion",
                    "tipo_documento": "DNI",
                    "numero_documento": "16161616",
                    "fecha_nacimiento": "1990-01-01",
                },
                headers={"Content-Type": "application/json"},
            )
            assert response.status_code == 500
            assert response.json()["code"] == "ERROR_INTERNO"
            assert response.json()["correlation_id"] == response.headers["X-Correlation-ID"]
            # Una segunda petición confirma que el servidor sigue sano.
            assert client.get("/").status_code == 404
    finally:
        process.terminate()
        with suppress(subprocess.TimeoutExpired):
            process.wait(timeout=10)
        if process.poll() is None:
            process.kill()

    output, _ = process.communicate(timeout=10)
    assert "Traceback" not in output
    assert "Exception in ASGI application" not in output
    assert "no such table" not in output
    assert "MarcadorCuerpo500" not in output
    assert "16161616" not in output
