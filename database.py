# IMPORTACIÓN DE LIBRERÍAS
import sqlite3
import os
import csv
import io
import pickle
from datetime import date, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# CONFIGURACIÓN DE LA BASE DE DATOS
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "MovimentosYCtaCte.db")
# CONEXIÓN A SQLITE
def conectar_bd():
    """
    Establece una conexión con la base de datos SQLite. """
    # Crear el directorio si no existe.
    os.makedirs(DB_DIR, exist_ok=True)
    # Establecer conexión.
    conexion = sqlite3.connect(DB_PATH)
    # Habilitar las claves foráneas.
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion
#CREACIÓN DE TABLAS
def crear_tablas():
    with conectar_bd() as conexion:
        cursor = conexion.cursor()
        # TABLA DE CUENTAS CORRIENTES
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS CtaCte (
                numeroCtaCte REAL PRIMARY KEY,
                rutTitularCta TEXT NOT NULL,
                nomTitularCta TEXT NOT NULL,
                saldoCta REAL NOT NULL DEFAULT 0,
                Clave TEXT
            )
        """)
        # TABLA DE MOVIMIENTOS
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Movimientos (
                idMovimientos INTEGER PRIMARY KEY AUTOINCREMENT,
                CtaCte_numeroCtaCte REAL NOT NULL,
                tipoMovimiento INTEGER NOT NULL
                    CHECK(tipoMovimiento IN (0, 1)),
                monto REAL NOT NULL,
                Fecha DATE,
                FOREIGN KEY (CtaCte_numeroCtaCte)
                    REFERENCES CtaCte(numeroCtaCte)
            )
        """)
        # ACTUALIZAR TABLAS EXISTENTES
        # Consultar columnas de CtaCte.
        cursor.execute("PRAGMA table_info(CtaCte)")
        columnas_cuentas = [
            columna[1].lower()
            for columna in cursor.fetchall()
        ]
        # Agregar Clave si todavía no existe.
        if "clave" not in columnas_cuentas:
            cursor.execute("""
                ALTER TABLE CtaCte
                ADD COLUMN Clave TEXT
            """)
            print("Campo Clave agregado correctamente.")
        # Consultar columnas de Movimientos.
        cursor.execute("PRAGMA table_info(Movimientos)")
        columnas_movimientos = [
            columna[1].lower()
            for columna in cursor.fetchall()
        ]
        # Agregar Fecha si todavía no existe.
        if "fecha" not in columnas_movimientos:
            cursor.execute("""
                ALTER TABLE Movimientos
                ADD COLUMN Fecha DATE
            """)
            print("Campo Fecha agregado correctamente.")
        # Guardar los cambios.
        conexion.commit()
    print("Base de datos inicializada correctamente.")
# CONSULTAS GENERALES PARA REPORTES
def obtener_datos_reporte(tabla):
    """
    Obtiene los encabezados y registros de la tabla
    seleccionada para generar reportes.
    """
    with conectar_bd() as conexion:
        cursor = conexion.cursor()
        # REPORTE DE CUENTAS CORRIENTES
        if tabla.lower() in ("ctacte", "cuentas"):
            encabezados = [
                "Número de cuenta",
                "RUT del titular",
                "Nombre del titular",
                "Saldo"
            ]
            # No se incluye el campo Clave.
            cursor.execute("""
                SELECT
                    numeroCtaCte,
                    rutTitularCta,
                    nomTitularCta,
                    saldoCta
                FROM CtaCte
                ORDER BY numeroCtaCte
            """)
        # REPORTE DE MOVIMIENTOS
        elif tabla.lower() == "movimientos":
            encabezados = [
                "ID Movimiento",
                "Número de cuenta",
                "Tipo de movimiento",
                "Monto",
                "Fecha"
            ]
            cursor.execute("""
                SELECT
                    idMovimientos,
                    CtaCte_numeroCtaCte,
                    CASE tipoMovimiento
                        WHEN 0 THEN 'Abono'
                        WHEN 1 THEN 'Cargo'
                    END,
                    monto,
                    Fecha
                FROM Movimientos
                ORDER BY idMovimientos DESC
            """)
        else:
            raise ValueError("Tabla no permitida.")
        registros = cursor.fetchall()
    return encabezados, registros
# DISEÑO GENERAL DE REPORTES EXCEL
def aplicar_estilos_excel(hoja):
    """
    Aplica formato visual a las hojas de Excel.
    """
    # Estilo de encabezados.
    for celda in hoja[1]:
        celda.font = Font(
            bold=True,
            color="FFFFFF"
        )
        celda.fill = PatternFill(
            fill_type="solid",
            fgColor="1260C4"
        )
        celda.alignment = Alignment(
            horizontal="center",
            vertical="center"
        )
    # Altura del encabezado.
    hoja.row_dimensions[1].height = 25
    # Ajustar automáticamente el ancho de las columnas.
    for columna in hoja.columns:
        longitud_maxima = 0
        letra_columna = get_column_letter(
            columna[0].column
        )
        for celda in columna:
            if celda.value is not None:
                longitud = len(str(celda.value))
                longitud_maxima = max(
                    longitud_maxima,
                    longitud
                )
        hoja.column_dimensions[letra_columna].width = min(
            longitud_maxima + 5,
            60
        )
    # Mantener visible el encabezado al desplazarse.
    hoja.freeze_panes = "A2"
    # Habilitar filtros dentro de Excel.
    hoja.auto_filter.ref = hoja.dimensions
# GENERACIÓN GENERAL DE ARCHIVOS EXCEL
def generar_archivo_excel(titulo, encabezados, registros):
    """
    Genera un archivo Excel en memoria utilizando openpyxl.
    """
    # Crear libro de Excel.
    libro = Workbook()
    # Obtener hoja activa.
    hoja = libro.active
    hoja.title = titulo
    # Insertar encabezados.
    hoja.append(encabezados)
    # Insertar registros.
    for registro in registros:
        hoja.append(list(registro))
    # Aplicar diseño visual.
    aplicar_estilos_excel(hoja)
    # Aplicar formato numérico a los montos y saldos.
    for indice, encabezado in enumerate(encabezados, start=1):
        if encabezado in ("Monto", "Saldo"):
            for fila in range(2, hoja.max_row + 1):
                hoja.cell(
                    row=fila,
                    column=indice
                ).number_format = '"$" #,##0'
        # Convertir fechas válidas a fechas reales de Excel.
        elif encabezado == "Fecha":
            for fila in range(2, hoja.max_row + 1):
                celda = hoja.cell(
                    row=fila,
                    column=indice
                )
                if isinstance(celda.value, str):
                    try:
                        celda.value = date.fromisoformat(
                            celda.value
                        )
                    except ValueError:
                        continue
                if isinstance(celda.value, (date, datetime)):
                    celda.number_format = "DD/MM/YYYY"
    # Crear archivo en memoria.
    archivo = io.BytesIO()
    # Guardar libro.
    libro.save(archivo)
    # Regresar al inicio del archivo.
    archivo.seek(0)
    return archivo

#EXPORTACIÓN GENERAL A EXCEL


def exportar_excel(tabla):
    """
    Exporta todos los registros de una tabla
    a un archivo Excel.
    """
    encabezados, registros = obtener_datos_reporte(tabla)
    if tabla.lower() in ("ctacte", "cuentas"):
        titulo = "Cuentas Corrientes"
    else:
        titulo = "Movimientos"
    return generar_archivo_excel(
        titulo,
        encabezados,
        registros
    )
#EXPORTAR MOVIMIENTOS FILTRADOS
def ExportarMovimientos(
    numero_cuenta,
    fecha_desde,
    fecha_hasta
):
    """
    Genera un reporte Excel con los movimientos
    de una cuenta corriente Por fechas.
    """
    # VALIDAR NÚMERO DE CUENTA
    try:
        numero_cuenta = int(numero_cuenta)
    except (ValueError, TypeError):
        raise ValueError(
            "El número de cuenta no es válido."
        )
    if numero_cuenta <= 0:
        raise ValueError(
            "El número de cuenta debe ser mayor que cero."
        )
    # VALIDAR FORMATO DE FECHAS
    try:
        desde = date.fromisoformat(fecha_desde)
        hasta = date.fromisoformat(fecha_hasta)
    except (ValueError, TypeError):
        raise ValueError(
            "Debe ingresar fechas válidas."
        )
    # Verificar el orden cronológico de las fechas.
    if desde > hasta:
        raise ValueError(
            "La fecha desde no puede ser mayor que la fecha hasta."
        )
    # CONSULTAR BASE DE DATOS
    with conectar_bd() as conexion:
        cursor = conexion.cursor()
        # Verificar que la cuenta exista.
        cursor.execute("""
            SELECT numeroCtaCte
            FROM CtaCte
            WHERE numeroCtaCte = ?
        """, (numero_cuenta,))
        cuenta = cursor.fetchone()
        if cuenta is None:
            raise ValueError(
                "La cuenta corriente seleccionada no existe."
            )
        # Consultar movimientos de la cuenta seleccionada
        # dentro del rango de fechas indicado.
        cursor.execute("""
            SELECT
                idMovimientos,
                CtaCte_numeroCtaCte,
                CASE tipoMovimiento
                    WHEN 0 THEN 'Abono'
                    WHEN 1 THEN 'Cargo'
                END,
                monto,
                Fecha
            FROM Movimientos
            WHERE CtaCte_numeroCtaCte = ?
                AND DATE(Fecha) BETWEEN DATE(?) AND DATE(?)
            ORDER BY DATE(Fecha) ASC, idMovimientos ASC
        """, (
            numero_cuenta,
            desde.isoformat(),
            hasta.isoformat()
        ))
        registros = cursor.fetchall()
    # ENCABEZADOS DEL REPORTE
    encabezados = [
        "ID Movimiento",
        "Número de cuenta",
        "Tipo de movimiento",
        "Monto",
        "Fecha"
    ]
    # GENERAR ARCHIVO EXCEL FILTRADO
    return generar_archivo_excel(
        "Movimientos Filtrados",
        encabezados,
        registros
    )
#REPORTE BINARIO DE CUENTAS

def ReporteCuentas():
    """
    Genera un archivo binario con todos los registros
    de la tabla CtaCte, excluyendo el campo Clave.
    """
    cuentas = []
    with conectar_bd() as conexion:
        cursor = conexion.cursor()
        # Consultar las cuentas sin incluir las claves.
        cursor.execute("""
            SELECT
                numeroCtaCte,
                rutTitularCta,
                nomTitularCta,
                saldoCta
            FROM CtaCte
            ORDER BY numeroCtaCte
        """)
        registros = cursor.fetchall()
        # Convertir los registros en diccionarios.
        for registro in registros:
            cuenta = {
                "numeroCtaCte": registro[0],
                "rutTitularCta": registro[1],
                "nomTitularCta": registro[2],
                "saldoCta": registro[3]
            }
            cuentas.append(cuenta)
    # Crear archivo binario en memoria.
    archivo = io.BytesIO()
    # Serializar los registros utilizando pickle.
    pickle.dump(
        cuentas,
        archivo,
        protocol=pickle.HIGHEST_PROTOCOL
    )
    # Regresar al inicio del archivo.
    archivo.seek(0)
    return archivo
# EJECUCIÓN DIRECTA DEL ARCHIVO

if __name__ == "__main__":

    crear_tablas()

    print("Base de datos disponible en:")

    print(DB_PATH)