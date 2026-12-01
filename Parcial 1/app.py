#!/usr/bin/env python3
"""
Gestor de artículos de presupuesto (CRUD desde la terminal).

Permite registrar, listar, buscar, editar y eliminar artículos.
Los datos se guardan en un archivo JSON (articulos.json) ubicado junto a
este script, por lo que persisten entre ejecuciones.

Uso:  python app.py
"""

import json
import os
import sys

# Ruta del archivo de datos (misma carpeta que el script)
ARCHIVO_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "articulos.json")


# ----------------------------------------------------------------------
# Persistencia
# ----------------------------------------------------------------------
def cargar_articulos():
    """Lee los artículos desde el archivo JSON. Devuelve una lista de dicts."""
    if not os.path.exists(ARCHIVO_DATOS):
        return []
    try:
        with open(ARCHIVO_DATOS, "r", encoding="utf-8") as f:
            datos = json.load(f)
        if not isinstance(datos, list):
            raise ValueError("Formato inesperado")
        return datos
    except (json.JSONDecodeError, ValueError):
        print("⚠️  El archivo de datos está dañado. Se iniciará con una lista vacía.")
        # Se conserva una copia del archivo dañado para no perder información.
        try:
            os.replace(ARCHIVO_DATOS, ARCHIVO_DATOS + ".bak")
            print(f"   (Copia del archivo original: {ARCHIVO_DATOS}.bak)")
        except OSError:
            pass
        return []
    except OSError as e:
        print(f"⚠️  No se pudo leer el archivo de datos: {e}")
        return []


def guardar_articulos(articulos):
    """Guarda la lista completa en el archivo JSON. Devuelve True si tuvo éxito."""
    try:
        # Se escribe primero a un archivo temporal para evitar corrupción si falla.
        temporal = ARCHIVO_DATOS + ".tmp"
        with open(temporal, "w", encoding="utf-8") as f:
            json.dump(articulos, f, ensure_ascii=False, indent=2)
        os.replace(temporal, ARCHIVO_DATOS)
        return True
    except OSError as e:
        print(f"❌ No se pudieron guardar los datos: {e}")
        return False


def siguiente_id(articulos):
    """Genera un identificador único (máximo existente + 1)."""
    return max((a["id"] for a in articulos), default=0) + 1


# ----------------------------------------------------------------------
# Entrada y validación
# ----------------------------------------------------------------------
def pedir_texto(mensaje, obligatorio=True, actual=None):
    """
    Pide un texto al usuario.
    - obligatorio: no acepta cadenas vacías.
    - actual: si se indica (modo edición), Enter conserva el valor actual.
    """
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if valor:
            return valor
        if actual is not None:
            return actual
        if not obligatorio:
            return ""
        print("   ⚠️  Este campo no puede estar vacío.")


def pedir_entero(mensaje, actual=None):
    """Pide un entero positivo (>= 1). Enter conserva el actual en edición."""
    sufijo = f" [{actual}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip()
        if not valor and actual is not None:
            return actual
        try:
            numero = int(valor)
            if numero < 1:
                raise ValueError
            return numero
        except ValueError:
            print("   ⚠️  Ingresa un número entero mayor o igual a 1.")


def pedir_decimal(mensaje, actual=None):
    """Pide un número decimal >= 0. Acepta coma o punto como separador."""
    sufijo = f" [{actual:.2f}]" if actual is not None else ""
    while True:
        valor = input(f"{mensaje}{sufijo}: ").strip().replace(",", ".")
        if not valor and actual is not None:
            return actual
        try:
            numero = float(valor)
            if numero < 0 or numero != numero or numero == float("inf"):
                raise ValueError
            return round(numero, 2)
        except ValueError:
            print("   ⚠️  Ingresa un número válido (ej. 12.50), no negativo.")


def confirmar(mensaje):
    """Pregunta sí/no. Devuelve True si el usuario responde s/si/sí."""
    return input(f"{mensaje} (s/n): ").strip().lower() in ("s", "si", "sí", "y", "yes")


# ----------------------------------------------------------------------
# Presentación
# ----------------------------------------------------------------------
def recortar(texto, ancho):
    """Recorta un texto a 'ancho' caracteres añadiendo '…' si es necesario."""
    return texto if len(texto) <= ancho else texto[: ancho - 1] + "…"


def mostrar_tabla(articulos):
    """Imprime los artículos en una tabla alineada, con subtotales y total."""
    if not articulos:
        print("   (No hay artículos para mostrar)")
        return

    encabezado = (
        f"{'ID':>4}  {'Nombre':<22} {'Categoría':<14} {'Cant.':>6} "
        f"{'P. Unit.':>10} {'Subtotal':>11}  Descripción"
    )
    print("\n" + encabezado)
    print("-" * (len(encabezado) + 20))

    total = 0.0
    for a in articulos:
        subtotal = a["cantidad"] * a["precio"]
        total += subtotal
        print(
            f"{a['id']:>4}  {recortar(a['nombre'], 22):<22} "
            f"{recortar(a['categoria'], 14):<14} {a['cantidad']:>6} "
            f"{a['precio']:>10.2f} {subtotal:>11.2f}  {recortar(a['descripcion'], 30)}"
        )

    print("-" * (len(encabezado) + 20))
    print(f"{'TOTAL DEL PRESUPUESTO:':>60} {total:>11.2f}")
    print(f"Artículos mostrados: {len(articulos)}\n")


# ----------------------------------------------------------------------
# Operaciones
# ----------------------------------------------------------------------
def registrar_articulo(articulos):
    """Opción 1: registra un nuevo artículo."""
    print("\n--- Registrar nuevo artículo ---")
    nombre = pedir_texto("Nombre")
    categoria = pedir_texto("Categoría")
    cantidad = pedir_entero("Cantidad")
    precio = pedir_decimal("Precio unitario")
    descripcion = pedir_texto("Descripción (opcional)", obligatorio=False)

    articulo = {
        "id": siguiente_id(articulos),
        "nombre": nombre,
        "categoria": categoria,
        "cantidad": cantidad,
        "precio": precio,
        "descripcion": descripcion,
    }
    articulos.append(articulo)
    if guardar_articulos(articulos):
        print(f"✅ Artículo '{nombre}' registrado con ID {articulo['id']}.")


def listar_articulos(articulos):
    """Opción 2: lista todos los artículos."""
    print("\n--- Lista de artículos ---")
    mostrar_tabla(articulos)


def filtrar(articulos, termino):
    """Devuelve artículos cuyo nombre o categoría contienen el término (sin distinguir mayúsculas)."""
    t = termino.lower()
    return [a for a in articulos if t in a["nombre"].lower() or t in a["categoria"].lower()]


def buscar_articulos(articulos):
    """Opción 3: busca por nombre o categoría."""
    print("\n--- Buscar artículos ---")
    termino = pedir_texto("Texto a buscar (nombre o categoría)")
    resultados = filtrar(articulos, termino)
    if not resultados:
        print(f"🔍 No se encontraron artículos para '{termino}'.")
    else:
        mostrar_tabla(resultados)


def seleccionar_articulo(articulos, accion):
    """
    Permite elegir un artículo por ID o por nombre.
    Si el nombre coincide con varios, pide al usuario el ID exacto.
    Devuelve el artículo elegido o None.
    """
    if not articulos:
        print("   (No hay artículos registrados)")
        return None

    entrada = pedir_texto(f"ID o nombre del artículo a {accion}")

    # 1) Intento por ID numérico
    if entrada.isdigit():
        for a in articulos:
            if a["id"] == int(entrada):
                return a

    # 2) Intento por nombre (exacto primero, luego parcial)
    exactos = [a for a in articulos if a["nombre"].lower() == entrada.lower()]
    candidatos = exactos or [a for a in articulos if entrada.lower() in a["nombre"].lower()]

    if not candidatos:
        print(f"❌ No se encontró ningún artículo con '{entrada}'.")
        return None
    if len(candidatos) == 1:
        return candidatos[0]

    print("Se encontraron varias coincidencias:")
    mostrar_tabla(candidatos)
    elegido = pedir_entero("Indica el ID exacto del artículo")
    for a in candidatos:
        if a["id"] == elegido:
            return a
    print("❌ Ese ID no está entre las coincidencias.")
    return None


def editar_articulo(articulos):
    """Opción 4: edita un artículo (Enter conserva el valor actual)."""
    print("\n--- Editar artículo ---")
    articulo = seleccionar_articulo(articulos, "editar")
    if not articulo:
        return

    print("Presiona Enter para mantener el valor actual.\n")
    articulo["nombre"] = pedir_texto("Nombre", actual=articulo["nombre"])
    articulo["categoria"] = pedir_texto("Categoría", actual=articulo["categoria"])
    articulo["cantidad"] = pedir_entero("Cantidad", actual=articulo["cantidad"])
    articulo["precio"] = pedir_decimal("Precio unitario", actual=articulo["precio"])
    # La descripción puede quedar vacía; se pide con un flujo especial.
    nueva_desc = input(f"Descripción [{articulo['descripcion']}] (Enter=mantener, '-'=vaciar): ").strip()
    if nueva_desc == "-":
        articulo["descripcion"] = ""
    elif nueva_desc:
        articulo["descripcion"] = nueva_desc

    if guardar_articulos(articulos):
        print(f"✅ Artículo ID {articulo['id']} actualizado.")


def eliminar_articulo(articulos):
    """Opción 5: elimina un artículo tras confirmación."""
    print("\n--- Eliminar artículo ---")
    articulo = seleccionar_articulo(articulos, "eliminar")
    if not articulo:
        return

    mostrar_tabla([articulo])
    if confirmar("¿Seguro que deseas eliminarlo?"):
        articulos.remove(articulo)
        if guardar_articulos(articulos):
            print("🗑️  Artículo eliminado.")
    else:
        print("Operación cancelada.")


# ----------------------------------------------------------------------
# Menú principal
# ----------------------------------------------------------------------
MENU = """
==============================
   GESTOR DE PRESUPUESTO
==============================
 1. Registrar artículo
 2. Listar todos los artículos
 3. Buscar (nombre o categoría)
 4. Editar artículo
 5. Eliminar artículo
 0. Salir
------------------------------"""


def main():
    """Bucle principal del programa."""
    articulos = cargar_articulos()
    acciones = {
        "1": registrar_articulo,
        "2": listar_articulos,
        "3": buscar_articulos,
        "4": editar_articulo,
        "5": eliminar_articulo,
    }

    while True:
        print(MENU)
        opcion = input("Elige una opción: ").strip()
        if opcion == "0":
            print("¡Hasta pronto! 👋")
            break
        accion = acciones.get(opcion)
        if accion is None:
            print("⚠️  Opción no válida. Intenta de nuevo.")
            continue
        try:
            accion(articulos)
        except (KeyboardInterrupt, EOFError):
            # Ctrl+C / Ctrl+D durante una operación: vuelve al menú.
            print("\nOperación cancelada.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n¡Hasta pronto! 👋")
        sys.exit(0)
