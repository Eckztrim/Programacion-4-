"""Instancia de Celery. KeyDB actúa como broker de mensajes."""
from celery import Celery

from config import Config

celery = Celery("biblioteca", broker=Config.CELERY_BROKER_URL, include=["tasks"])
celery.conf.update(
    task_ignore_result=True,  # no se necesita backend de resultados
    task_soft_time_limit=30,  # evita que un SMTP colgado bloquee el worker
    task_time_limit=40,
    broker_connection_retry_on_startup=True,
    # Si el broker está caído, la web no debe quedarse esperando
    broker_transport_options={"socket_connect_timeout": 3, "socket_timeout": 5},
    task_publish_retry_policy={"max_retries": 1},
)
