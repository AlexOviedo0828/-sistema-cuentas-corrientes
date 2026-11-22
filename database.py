import sqlite3
from pathlib import Path
import csv
import io


# ============================================================
# RUTA DE LA BASE DE DATOS
# ============================================================

RUTA_BD = (
    Path(__file__).resolve().parent
    / "database"
    / "MovimentosYCtaCte.db"
)


# ============================================================
# CONEXIÓN CON SQLITE
# ============================================================

def conectar_bd():
    """
    Establece una conexión con la base de datos SQLite.
    """

    # Crear la carpeta database si no existe
    RUTA_BD.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Conectar con SQLite
    conexion = sqlite3.connect(RUTA_BD)

    # Activar las claves foráneas
    conexion.execute("PRAGMA foreign_keys = ON")

    return conexion


# ============================================================
# CREACIÓN DE TABLAS
# ============================================================

def crear_tablas():
    """
    Crea las tablas CtaCte y Movimientos
    si todavía no existen.
    """

    with conectar_bd() as conexion:

        # ----------------------------------------------------
        # TABLA CUENTAS CORRIENTES
        # ----------------------------------------------------

        conexion.execute("""
            CREATE TABLE IF NOT EXISTS CtaCte (

                numeroCtaCte REAL PRIMARY KEY,

                rutTitularCta TEXT NOT NULL,

                nomTitularCta TEXT NOT NULL,

                saldoCta REAL NOT NULL DEFAULT 0

            )
        """)

        # ----------------------------------------------------
        # TABLA MOVIMIENTOS
        # ----------------------------------------------------

        conexion.execute("""
            CREATE TABLE IF NOT EXISTS Movimientos (

                idMovimientos INTEGER PRIMARY KEY AUTOINCREMENT,

                CtaCte_numeroCtaCte REAL NOT NULL,

                tipoMovimiento INTEGER NOT NULL
                    CHECK (tipoMovimiento IN (0, 1)),

                monto REAL NOT NULL
                    CHECK (monto > 0),

                FOREIGN KEY (CtaCte_numeroCtaCte)
                    REFERENCES CtaCte(numeroCtaCte)

            )
        """)

    print("Base de datos conectada correctamente.")
    print("Tablas CtaCte y Movimientos verificadas correctamente.")


# ============================================================
# - EXPORTAR REGISTROS A CSV
# ============================================================

def exportar_csv(tabla):
    """
    Exporta los registros almacenados en SQLite.

    Tablas permitidas:
    - CtaCte
    - Movimientos

    Retorna el contenido del archivo CSV.
    """

    # --------------------------------------------------------
    # CONFIGURACIÓN DE CONSULTAS
    # --------------------------------------------------------

    consultas = {

        # EXPORTAR CUENTAS CORRIENTES
        "CtaCte": {

            "sql": """
                SELECT
                    numeroCtaCte,
                    rutTitularCta,
                    nomTitularCta,
                    saldoCta
                FROM CtaCte
                ORDER BY numeroCtaCte
            """,

            "columnas": [
                "Numero de cuenta",
                "RUT del titular",
                "Nombre del titular",
                "Saldo actual"
            ]
        },

        # EXPORTAR MOVIMIENTOS
        "Movimientos": {

            "sql": """
                SELECT
                    idMovimientos,
                    CtaCte_numeroCtaCte,
                    tipoMovimiento,
                    monto
                FROM Movimientos
                ORDER BY idMovimientos
            """,

            "columnas": [
                "ID movimiento",
                "Numero de cuenta",
                "Tipo de movimiento",
                "Monto"
            ]
        }

    }

    # --------------------------------------------------------
    # VALIDAR TABLA
    # --------------------------------------------------------

    if tabla not in consultas:

        raise ValueError(
            "La tabla solicitada no está permitida."
        )

    configuracion = consultas[tabla]

    # --------------------------------------------------------
    # CREAR ARCHIVO CSV EN MEMORIA
    # --------------------------------------------------------

    archivo = io.StringIO(newline="")

    escritor = csv.writer(
        archivo,
        delimiter=";"
    )

    # Agregar encabezados
    escritor.writerow(
        configuracion["columnas"]
    )

    # --------------------------------------------------------
    # CONSULTAR SQLITE
    # --------------------------------------------------------

    with conectar_bd() as conexion:

        registros = conexion.execute(
            configuracion["sql"]
        ).fetchall()

        # ----------------------------------------------------
        # ESCRIBIR REGISTROS
        # ----------------------------------------------------

        for registro in registros:

            registro = list(registro)

            # Convertir tipo de movimiento
            if tabla == "Movimientos":

                if registro[2] == 0:

                    registro[2] = "Abono"

                elif registro[2] == 1:

                    registro[2] = "Cargo"

            escritor.writerow(registro)

    # --------------------------------------------------------
    # DEVOLVER CONTENIDO CSV
    # --------------------------------------------------------

    contenido = archivo.getvalue()

    archivo.close()

    return contenido


# ============================================================
# VERIFICAR ESTRUCTURA DE LA BASE DE DATOS
# ============================================================

def verificar_base_datos():
    """
    Muestra las tablas y columnas existentes
    en nuestra base de datos SQLite.
    """

    with conectar_bd() as conexion:

        tablas = conexion.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        print("\n======================================")
        print(" ESTRUCTURA DE LA BASE DE DATOS")
        print("======================================")

        for tabla in tablas:

            nombre_tabla = tabla[0]

            print(f"\nTabla: {nombre_tabla}")

            columnas = conexion.execute(
                f'PRAGMA table_info("{nombre_tabla}")'
            ).fetchall()

            for columna in columnas:

                print(
                    f" - {columna[1]} ({columna[2]})"
                )

        print("\n======================================")


# ============================================================
# EJECUTAR ARCHIVO
# ============================================================

if __name__ == "__main__":

    crear_tablas()

    verificar_base_datos()