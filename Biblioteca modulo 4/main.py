"""
main.py
Interfaz de consola de la biblioteca personal (versión MongoDB).
Muestra el menú, pide datos al usuario y delega el trabajo a database.py.
"""
from pymongo.errors import PyMongoError

import database as db


# ---------- Utilidades de entrada/salida ----------

def pedir_texto(mensaje, obligatorio=True, actual=None):
    """
    Pide un texto por consola.
    - obligatorio=True: repite hasta que el usuario escriba algo.
    - actual: si se indica (modo edición), Enter conserva el valor actual.
    """
    while True:
        sufijo = f" [{actual}]" if actual is not None else ""
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if valor:
            return valor
        if actual is not None:
            return actual
        if not obligatorio:
            return ""
        print("  Este campo no puede estar vacío.")


def pedir_estado(actual=None):
    """Pide el estado de lectura (s/n). En edición, Enter conserva el actual."""
    sufijo = ""
    if actual is not None:
        sufijo = f" [{'s' if actual else 'n'}]"
    while True:
        r = input(f"¿Ya lo leíste? (s/n){sufijo}: ").strip().lower()
        if r in ("s", "si", "sí"):
            return True
        if r in ("n", "no"):
            return False
        if r == "" and actual is not None:
            return bool(actual)
        print("  Responde 's' o 'n'.")


def pedir_id(mensaje="ID del libro"):
    """Pide un _id de MongoDB (24 caracteres hex); devuelve None si no es válido."""
    valor = input(f"{mensaje}: ").strip()
    libro_id = db.convertir_id(valor)
    if libro_id is None:
        print("  ID no válido: debe tener 24 caracteres hexadecimales "
              "(cópialo del listado).")
    return libro_id


def mostrar_libros(libros):
    """Imprime una lista de libros en formato de tabla."""
    if not libros:
        print("  (sin resultados)")
        return
    print(f"\n{'ID':<24} {'Título':<28} {'Autor':<20} {'Género':<13} Estado")
    print("-" * 94)
    for l in libros:
        # .get() tolera documentos antiguos o incompletos sin romper el listado
        titulo = str(l.get("titulo", "?"))
        autor = str(l.get("autor", "?"))
        genero = str(l.get("genero", "?"))
        estado = "Leído" if l.get("leido") else "No leído"
        print(f"{str(l['_id']):<24} {titulo[:27]:<28} {autor[:19]:<20} "
              f"{genero[:12]:<13} {estado}")
    print(f"\nTotal: {len(libros)} libro(s)")


# ---------- Opciones del menú ----------

def opcion_agregar(col):
    print("\n--- Agregar libro ---")
    titulo = pedir_texto("Título")
    autor = pedir_texto("Autor")
    genero = pedir_texto("Género")
    leido = pedir_estado()
    nuevo_id = db.agregar_libro(col, titulo, autor, genero, leido)
    print(f"  Libro agregado con ID {nuevo_id}.")


def opcion_actualizar(col):
    print("\n--- Actualizar libro ---")
    libro_id = pedir_id()
    if libro_id is None:
        return
    libro = db.obtener_libro(col, libro_id)
    if libro is None:
        print("  No existe un libro con ese ID.")
        return
    print("  (Enter para conservar el valor actual)")
    titulo = pedir_texto("Título", actual=libro.get("titulo", ""))
    autor = pedir_texto("Autor", actual=libro.get("autor", ""))
    genero = pedir_texto("Género", actual=libro.get("genero", ""))
    leido = pedir_estado(actual=libro.get("leido", False))
    db.actualizar_libro(col, libro_id, titulo, autor, genero, leido)
    print("  Libro actualizado.")


def opcion_eliminar(col):
    print("\n--- Eliminar libro ---")
    libro_id = pedir_id()
    if libro_id is None:
        return
    libro = db.obtener_libro(col, libro_id)
    if libro is None:
        print("  No existe un libro con ese ID.")
        return
    confirmar = input(f"  ¿Eliminar '{libro.get('titulo', '?')}'? (s/n): ").strip().lower()
    if confirmar in ("s", "si", "sí"):
        db.eliminar_libro(col, libro_id)
        print("  Libro eliminado.")
    else:
        print("  Operación cancelada.")


def opcion_listar(col):
    print("\n--- Listado de libros ---")
    mostrar_libros(db.listar_libros(col))


def opcion_buscar(col):
    print("\n--- Buscar libros ---")
    print("  1. Por título\n  2. Por autor\n  3. Por género")
    campos = {"1": "titulo", "2": "autor", "3": "genero"}
    eleccion = input("Buscar por: ").strip()
    if eleccion not in campos:
        print("  Opción no válida.")
        return
    texto = pedir_texto("Texto a buscar")
    resultados = db.buscar_libros(col, campos[eleccion], texto)
    if not resultados:
        print(f"  No se encontraron libros con '{texto}' en {campos[eleccion]}.")
        return
    mostrar_libros(resultados)


# ---------- Programa principal ----------

MENU = """
========== BIBLIOTECA PERSONAL ==========
 1. Agregar libro
 2. Actualizar libro
 3. Eliminar libro
 4. Ver listado de libros
 5. Buscar libros
 6. Salir
=========================================="""


def main():
    try:
        cliente, col = db.conectar()
    except db.ErrorConexion as e:
        print("No se pudo conectar a MongoDB.")
        print("  Verifica que el servicio esté activo o que MONGODB_URI sea correcta.")
        print(f"  Detalle: {e}")
        return

    try:
        db.preparar_coleccion(col)
    except PyMongoError as e:
        print(f"  Aviso: no se pudo preparar la colección ({e}).")

    acciones = {
        "1": opcion_agregar,
        "2": opcion_actualizar,
        "3": opcion_eliminar,
        "4": opcion_listar,
        "5": opcion_buscar,
    }
    try:
        while True:
            print(MENU)
            opcion = input("Elige una opción: ").strip()
            if opcion == "6":
                print("¡Hasta pronto!")
                break
            accion = acciones.get(opcion)
            if not accion:
                print("  Opción no válida. Elige un número del 1 al 6.")
                continue
            try:
                accion(col)
            except ValueError as e:  # documento mal estructurado
                print(f"  Datos no válidos: {e}")
            except PyMongoError as e:  # conexión perdida, validación del servidor...
                print(f"  Error de base de datos: {e}")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma interrumpido. ¡Hasta pronto!")
    finally:
        cliente.close()  # se cierra la conexión pase lo que pase


if __name__ == "__main__":
    main()
