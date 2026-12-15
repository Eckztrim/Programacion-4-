"""Rutas de la biblioteca personal (cliente de la API REST)."""
import secrets

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

import api_client as api
from config import Config

app = Flask(__name__)
app.config.from_object(Config)
# Respeta las cabeceras que envía Nginx (un solo proxy delante)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

CAMPOS = {"titulo": "Título", "autor": "Autor", "genero": "Género"}


@app.before_request
def verificar_csrf():
    """Rechaza formularios enviados desde otros sitios."""
    if request.method == "POST":
        token = session.get("csrf")
        if not token or not secrets.compare_digest(request.form.get("csrf", "").encode(), token.encode()):
            abort(400)


@app.context_processor
def token_csrf():
    session.setdefault("csrf", secrets.token_hex(16))
    return {"csrf": session["csrf"]}


def leer_formulario():
    datos = {c: request.form.get(c, "").strip() for c in CAMPOS}
    datos["leido"] = request.form.get("leido") == "si"
    return datos


def guardar(libro_id=None):
    """Muestra o envía el formulario de alta y edición."""
    editando = libro_id is not None
    libro, errores = {}, {}
    if request.method == "POST":
        libro = leer_formulario()
        try:
            if editando:
                api.actualizar(libro_id, libro)
                flash("Cambios guardados.", "success")
            else:
                respuesta = api.crear(libro)
                flash(f"Libro «{libro['titulo']}» agregado.", "success")
                avisar(respuesta)
            return redirect(url_for("listar"))
        except api.ApiError as e:
            if e.estado == 404:
                abort(404)
            errores = e.campos
            flash(e.mensaje, "danger")
    elif editando:
        libro = api.obtener(libro_id)
    return render_template("formulario.html", libro=libro, errores=errores, editando=editando, campos=CAMPOS)


def avisar(respuesta):
    if isinstance(respuesta, dict) and respuesta.get("aviso"):
        flash(respuesta["aviso"], "warning")


@app.route("/")
def listar():
    return render_template("lista.html", libros=api.listar())


@app.route("/buscar")
def buscar():
    texto = request.args.get("q", "").strip()
    campo = request.args.get("campo", "titulo")
    if campo not in CAMPOS:
        campo = "titulo"
    libros = api.listar(campo, texto) if texto else []
    return render_template("buscar.html", libros=libros, q=texto, campo=campo, campos=CAMPOS)


@app.route("/libros/nuevo", methods=["GET", "POST"])
def agregar():
    return guardar()


@app.route("/libros/<int:libro_id>/editar", methods=["GET", "POST"])
def editar(libro_id):
    return guardar(libro_id)


@app.route("/libros/<int:libro_id>/eliminar", methods=["GET", "POST"])
def eliminar(libro_id):
    if request.method == "GET":
        return render_template("confirmar_eliminar.html", libro=api.obtener(libro_id))
    respuesta = api.eliminar(libro_id)
    flash("Libro eliminado.", "success")
    avisar(respuesta)
    return redirect(url_for("listar"))


@app.errorhandler(404)
def no_encontrado(e):
    return render_template("error.html", mensaje="No se encontró esa página o libro."), 404


@app.errorhandler(400)
def solicitud_invalida(e):
    return render_template("error.html", mensaje="El formulario venció. Recarga la página e inténtalo de nuevo."), 400


@app.errorhandler(api.ApiError)
def error_api(e):
    app.logger.warning("Error de la API (%s): %s", e.estado, e.mensaje)
    estado = e.estado if e.estado in (404, 503, 504) else 502
    return render_template("error.html", mensaje=e.mensaje), estado


if __name__ == "__main__":
    app.run()
