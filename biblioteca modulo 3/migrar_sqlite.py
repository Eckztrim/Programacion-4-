"""
migrar_sqlite.py
Copia los libros de la base SQLite anterior (biblioteca.db) hacia MariaDB.
Uso:  python migrar_sqlite.py [ruta/a/biblioteca.db]
Es opcional: solo sirve si ya tenías libros guardados en SQLite.
"""
import sqlite3
import sys

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

import database as db
from models import Libro

ruta = sys.argv[1] if len(sys.argv) > 1 else "biblioteca.db"

try:
    origen = sqlite3.connect(ruta)
    filas = origen.execute(
        "SELECT id, titulo, autor, genero, leido FROM libros ORDER BY id"
    ).fetchall()
    origen.close()
except sqlite3.Error as e:
    sys.exit(f"No se pudo leer '{ruta}': {e}")

try:
    db.verificar_conexion()
    db.crear_tablas()
    with db.SessionLocal() as session:
        if session.scalar(select(func.count()).select_from(Libro)):
            sys.exit("La tabla 'libros' de MariaDB ya tiene datos; migración cancelada.")
        session.add_all(
            Libro(id=i, titulo=t, autor=a, genero=g, leido=bool(l))
            for i, t, a, g, l in filas
        )
        session.commit()
    print(f"Migrados {len(filas)} libro(s) a MariaDB.")
except SQLAlchemyError as e:
    sys.exit(f"Error al migrar: {e}")
