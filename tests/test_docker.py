"""Pruebas de la sesión Docker: acceso sin credencial, solo lectura, reinicio y guardado.

Necesitan Docker y la imagen construida; se ejecutan con
    DI105_DOCKER=1 python -m pytest tests/test_docker.py
"""
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(
    os.environ.get("DI105_DOCKER") != "1" or not shutil.which("docker"),
    reason="define DI105_DOCKER=1 con Docker disponible")

# Cliente RFB mínimo: pide la lista de seguridad y responde al reto sin conocer la clave.
SONDA_RFB = r"""
import socket, struct, sys
s = socket.create_connection(("127.0.0.1", 5900), timeout=5)
assert s.recv(12).startswith(b"RFB ")
s.sendall(b"RFB 003.008\n")
n = s.recv(1)[0]
tipos = list(s.recv(n))
print("tipos", tipos)
if 1 in tipos:
    sys.exit("acepta conexiones sin contraseña")
s.sendall(bytes([2]))
reto = s.recv(16)
s.sendall(bytes(16))
resultado = struct.unpack(">I", s.recv(4))[0]
print("resultado", resultado)
sys.exit(0 if resultado != 0 else "aceptó una respuesta falsa")
"""


def _compose(*args, env, check=True):
    return subprocess.run(["docker", "compose", "-p", "di105prueba", *args], cwd=RAIZ, env=env,
                          capture_output=True, text=True, check=check, timeout=600)


def _esperar_listo(env, veces=1, limite=120):
    fin = time.time() + limite
    while time.time() < fin:
        logs = _compose("logs", "laboratorio", env=env).stdout
        if logs.count("Laboratorio listo") >= veces:
            return logs
        time.sleep(2)
    pytest.fail("el laboratorio no arrancó:\n" + logs)


@pytest.fixture(scope="module")
def sesion():
    # Dentro de ./trabajo (ignorada por Git): Docker Desktop comparte esa ruta, no /var/folders.
    trabajo = Path(tempfile.mkdtemp(prefix="prueba-docker-", dir=RAIZ / "trabajo"))
    trabajo.chmod(0o777)  # el contenedor escribe como el usuario alumno (uid 1000)
    env = {**os.environ, "DI105_TRABAJO": str(trabajo), "VNC_PASSWORD": ""}
    _compose("up", "-d", "laboratorio", env=env)
    try:
        yield env, trabajo, _esperar_listo(env)
    finally:
        _compose("down", env=env, check=False)
        shutil.rmtree(trabajo, ignore_errors=True)


def _exec(env, codigo):
    return _compose("exec", "-T", "laboratorio", "sh", "-c", codigo, env=env, check=False)


def test_sin_credencial_se_niega_el_acceso(sesion):
    env, _, logs = sesion
    assert re.search(r"Contraseña de esta sesión: \S{8}", logs)
    r = _compose("exec", "-T", "laboratorio", "python", "-c", SONDA_RFB, env=env, check=False)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "tipos [2]" in r.stdout


def test_material_en_solo_lectura_y_trabajo_escribible(sesion):
    env, trabajo, _ = sesion
    assert _exec(env, "touch /lab/02_CODIGO/intento").returncode != 0
    assert _exec(env, "touch /lab/trabajo/exportaciones/ok").returncode == 0
    assert (trabajo / "exportaciones" / "ok").exists()
    assert (trabajo / "cuadernos" / "01_aplicaciones.ipynb").exists()


def test_reinicio_conserva_lo_guardado_y_renueva_la_clave(sesion):
    env, trabajo, logs = sesion
    assert _exec(env, "echo '{}' > /lab/trabajo/exportaciones/guardado.json").returncode == 0
    assert _exec(env, "echo cambio >> /lab/trabajo/cuadernos/01_aplicaciones.ipynb").returncode == 0
    _compose("restart", "laboratorio", env=env)
    logs2 = _esperar_listo(env, veces=2)
    claves = re.findall(r"Contraseña de esta sesión: (\S+)", logs2)
    assert len(claves) >= 2 and claves[-1] != claves[0]
    assert (trabajo / "exportaciones" / "guardado.json").read_text() == "{}\n"
    assert (trabajo / "cuadernos" / "01_aplicaciones.ipynb").read_text().endswith("cambio\n")
    assert "abrir_laboratorio.py" in _exec(env, "tr \"\\\\0\" \" \" < /proc/1/cmdline").stdout
