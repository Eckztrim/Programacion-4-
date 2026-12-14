"""Tareas en segundo plano. Las ejecuta el worker, no la web."""
import logging
from smtplib import SMTPAuthenticationError, SMTPRecipientsRefused

from flask import Flask, render_template
from flask_mail import Mail, Message

from celery_app import celery
from config import Config

log = logging.getLogger(__name__)

# App mínima para que Flask-Mail y Jinja2 funcionen dentro del worker
correo_app = Flask(__name__)
correo_app.config.from_object(Config)
mail = Mail(correo_app)

ASUNTOS = {"agregado": "Libro agregado", "eliminado": "Libro eliminado"}


@celery.task(
    autoretry_for=(OSError,),  # incluye SMTPException y fallos de red
    dont_autoretry_for=(SMTPAuthenticationError, SMTPRecipientsRefused),
    retry_backoff=10,  # espera creciente entre reintentos
    max_retries=5,
)
def enviar_correo(accion, libro):
    destino = correo_app.config["MAIL_DESTINATARIO"]
    if not destino or not correo_app.config["MAIL_DEFAULT_SENDER"]:
        log.error("Faltan MAIL_DESTINATARIO o el remitente en .env; no se envía el correo.")
        return
    with correo_app.app_context():
        titulo = " ".join(libro["titulo"].split())  # sin saltos de línea en el asunto
        mensaje = Message(subject=f"{ASUNTOS[accion]}: {titulo}", recipients=[destino])
        mensaje.body = render_template("email/libro.txt", accion=accion, libro=libro)
        mail.send(mensaje)
    log.info("Correo enviado: libro %s", accion)
