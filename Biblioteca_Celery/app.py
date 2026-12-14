"""Rutas de la biblioteca personal (Flask + KeyDB)."""
import secrets

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from redis.exceptions import RedisError
from werkzeug.middleware.proxy_fix import ProxyFix

import database as db
from config import Config
from tasks import enviar_correo

app = Flask(__name__)
app.config.from_object(Config)
# Respeta las cabeceras que envía Nginx (un solo proxy delante)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
r = db.conectar(Config.KEYDB_HOST, Config.KEYDB_PORT, Config.KEYDB_PASSWORD, Config.KEYDB_DB)

CAMPOS = {"titulo": "Título", "autor": "Autor", "genero": "Género"}
MAXIMO = 200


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


def leer_formulario(libro_id=None):
    """Devuelve (datos, errores) a partir del formulario enviado."""
    datos = {c: request.form.get(c, "").strip() for c in CAMPOS}
    estado = request.form.get("leido")
    errores = {}
    for campo, nombre in CAMPOS.items():
        if not datos[campo]:
            errores[campo] = f"Escribe el {nombre.lower()}."
        elif len(datos[campo]) > MAXIMO:
            errores[campo] = f"Usa como máximo {MAXIMO} caracteres."
    if estado not in ("si", "no"):
        errores["leido"] = "Elige un estado de lectura."
    datos["leido"] = estado == "si"
    if not errores and db.existe_duplicado(r, datos["titulo"], datos["autor"], libro_id):
        errores["titulo"] = "Ya existe un libro con ese título y autor."
    return datos, errores


def libro_o_404(libro_id):
    try:
        libro = db.obtener_libro(r, libro_id)
    except ValueError:  # JSON dañado
        libro = None
    if libro is None:
        abort(404)
    return libro


def notificar(accion, libro):
    """Encola el correo. Un fallo aquí no deshace la operación sobre el libro."""
    try:
        enviar_correo.delay(accion, libro)
    except Exception:  # el broker puede fallar con distintos tipos de error
        app.logger.exception("No se pudo encolar el correo")
        flash("El cambio se guardó, pero no se pudo programar el correo.", "warning")


@app.route("/")
def listar():
    return render_template("lista.html", libros=db.listar_libros(r))


@app.route("/buscar")
def buscar():
    texto = request.args.get("q", "").strip()
    campo = request.args.get("campo", "titulo")
    if campo not in CAMPOS:
        campo = "titulo"
    libros = db.buscar_libros(r, campo, texto) if texto else []
    return render_template("buscar.html", libros=libros, q=texto, campo=campo, campos=CAMPOS)


@app.route("/libros/nuevo", methods=["GET", "POST"])
def agregar():
    datos, errores = {}, {}
    if request.method == "POST":
        datos, errores = leer_formulario()
        if not errores:
            db.agregar_libro(r, **datos)
            notificar("agregado", datos)
            flash(f"Libro «{datos['titulo']}» agregado.", "success")
            return redirect(url_for("listar"))
        flash("No se guardó el libro. Revisa los campos marcados.", "danger")
    return render_template("formulario.html", libro=datos, errores=errores, editando=False, campos=CAMPOS)


@app.route("/libros/<int:libro_id>/editar", methods=["GET", "POST"])
def editar(libro_id):
    libro, errores = libro_o_404(libro_id), {}
    if request.method == "POST":
        libro, errores = leer_formulario(libro_id)
        if not errores:
            if db.actualizar_libro(r, libro_id, **libro):
                flash("Cambios guardados.", "success")
            else:
                flash("El libro ya no existe.", "danger")
            return redirect(url_for("listar"))
        flash("No se guardaron los cambios. Revisa los campos marcados.", "danger")
    return render_template("formulario.html", libro=libro, errores=errores, editando=True, campos=CAMPOS)


@app.route("/libros/<int:libro_id>/eliminar", methods=["GET", "POST"])
def eliminar(libro_id):
    """GET muestra la confirmación; POST elimina."""
    if request.method == "GET":
        return render_template("confirmar_eliminar.html", libro=libro_o_404(libro_id))
    libro = libro_o_404(libro_id)  # se leen los datos antes de borrar
    if db.eliminar_libro(r, libro_id):
        flash("Libro eliminado.", "success")
        notificar("eliminado", libro)
    else:
        flash("Ese libro ya no existe.", "danger")
    return redirect(url_for("listar"))


@app.errorhandler(404)
def no_encontrado(e):
    return render_template("error.html", mensaje="No se encontró esa página o libro."), 404


@app.errorhandler(400)
def solicitud_invalida(e):
    return render_template("error.html", mensaje="El formulario venció. Recarga la página e inténtalo de nuevo."), 400


@app.errorhandler(RedisError)
def sin_base_de_datos(e):
    app.logger.error("Error de KeyDB: %s", e)
    return render_template("error.html", mensaje="No se pudo conectar a KeyDB. Comprueba que esté activo y revisa el archivo .env."), 503


if __name__ == "__main__":
    app.run()
