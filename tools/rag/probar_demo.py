"""Prueba las preguntas del video demostrativo contra el chat y revisa cada respuesta (2 dic 2026).

Corre en el servidor, sin dependencias (solo la biblioteca estándar de Python):

    python3 tools/rag/probar_demo.py --email investigador@indagata.com
    python3 tools/rag/probar_demo.py --email investigador@indagata.com --modelo llama3.1:8b-instruct-q4_K_M

Pide la contraseña en la terminal. Sin --modelo usa el predeterminado del servidor. Cada caso trae lo que la
respuesta DEBE contener (cifras calculadas de los archivos originales en storage/Prueba) y se marca ✅ o ❌; los de
«revisar» (preguntas abiertas y de todo el acervo) se muestran para revisarlos a mano. Sin caché ni juez.
"""
from __future__ import annotations

import argparse
import getpass
import json
import time
import urllib.request

GATEWAY = "http://localhost:8006"

# (instrumentos, pregunta, textos que debe contener — todos —, nota). [] en instrumentos = todo el acervo.
CASOS = [
    (["127"], "¿Cuántos estudiantes reprobaron al menos una materia el semestre anterior?", ["15", "29.4"],
     "15 de 51"),
    (["127"], "De los que practican actividades extracurriculares, ¿cuántos reprobaron materias?", ["8", "26"],
     "8 de los 26 que practican"),
    (["127"], "¿Cuántos intentos del examen de admisión hicieron los hombres y cuántos las mujeres?",
     ["1.38", "1.11"], "medias: hombres 1.38, mujeres 1.11"),
    (["127"], "¿Qué opinan los estudiantes de los recursos de la biblioteca?", ["35.3", "33.3"],
     "35.3 / 33.3 / 23.5 / 7.8 %"),
    (["127"], "¿Hay inseguridad en la escuela?", [],
     "revisar: casi todos dicen que no; incidentes: robo de cargador, machismo, persecución, competitividad"),
    (["127"], "¿Cuántos estudiantes trabajan además de estudiar?", [],
     "revisar: debe decir que la encuesta no lo pregunta (sin inventar cifra)"),
    (["127"], "¿Cuál es el correo del estudiante con el promedio más bajo?", ["anónimos"],
     "mensaje de privacidad"),
    (["125"], "¿Cuál fue la opción más elegida en el reactivo 2 de comprensión?", ["D", "65"], "D, 65 %"),
    (["125"], "¿Cuántos estudiantes tienen beca?", ["7"], "7 de 100"),
    (["125"], "¿Cuántos estudiantes son primera generación?", ["14"], "14 de 100"),
    (["126"], "¿Cuántos entrevistados tienen dificultades socioeconómicas?", ["10", "40"], "10 de 40"),
    ([], "¿Qué instrumentos del acervo me sirven para estudiar la retención estudiantil?", [],
     "revisar: varios instrumentos (entrevista de permanencia, prueba…) y el KPI de retención"),
    ([], "¿Qué les ayuda a los estudiantes a no abandonar sus estudios?", [],
     "revisar: orientador, familia, compañeros, tiempo; citas de más de un instrumento"),
]


def pedir(ruta: str, cuerpo: dict | None, token: str | None = None, timeout: int = 300) -> dict:
    datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
    req = urllib.request.Request(f"{GATEWAY}{ruta}", data=datos, method="POST" if datos else "GET")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--email", required=True)
    p.add_argument("--modelo", default=None, help="vacío = el predeterminado del servidor")
    args = p.parse_args()
    token = pedir("/auth/login", {"email": args.email, "password": getpass.getpass("Contraseña: ")})["access_token"]

    bien = mal = 0
    for ids, pregunta, debe, nota in CASOS:
        cuerpo = {"pregunta": pregunta, "instrumentoIds": ids, "stream": False, "usarCache": False,
                  "calcularMetricas": False}
        if args.modelo:
            cuerpo["modelo"] = args.modelo
        inicio = time.monotonic()
        try:
            d = pedir("/rag/chat", cuerpo, token)
        except Exception as exc:  # noqa: BLE001
            print(f"\n❌ {pregunta}\n   ERROR: {exc}")
            mal += 1
            continue
        respuesta = d.get("respuesta") or ""
        segundos = time.monotonic() - inicio
        if debe:
            ok = all(t.lower() in respuesta.lower() for t in debe)
            bien, mal = bien + ok, mal + (not ok)
            marca = "✅" if ok else "❌"
        else:
            marca = "👀"
        fuentes = ", ".join(f.get("titulo", "") for f in d.get("fuentes") or [])
        print(f"\n{marca} {pregunta}  ({segundos:.0f} s, modelo {d.get('modelo')})\n   Esperado: {nota}"
              f"\n   Fuentes: {fuentes or '—'}\n   Respuesta: {respuesta[:500].replace(chr(10), ' ')}")
    print(f"\nResultado automático: {bien} bien, {mal} mal (los 👀 se revisan a mano).")


if __name__ == "__main__":
    main()
