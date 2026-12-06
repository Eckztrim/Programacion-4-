"""
models.py
Modelos ORM (SQLAlchemy 2.0). Cada clase representa una tabla de MariaDB y
cada atributo una columna: ya no se escribe SQL a mano para el CRUD.
"""
from sqlalchemy import Boolean, String, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Clase base de la que heredan todos los modelos."""


class Libro(Base):
    __tablename__ = "libros"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    autor: Mapped[str] = mapped_column(String(150), nullable=False)
    genero: Mapped[str] = mapped_column(String(100), nullable=False)
    # En MariaDB un BOOLEAN es un TINYINT(1): 0 = no leído, 1 = leído.
    leido: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0")
    )

    def __repr__(self):
        return f"<Libro id={self.id} titulo={self.titulo!r} autor={self.autor!r}>"
