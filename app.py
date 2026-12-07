# ==========================================
# IMPORTACIÓN DE LIBRERÍAS
# ==========================================

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    send_file
)

from database import (
    conectar_bd,
    crear_tablas,
    exportar_csv,
    exportar_excel,
    ExportarMovimientos,
    ReporteCuentas
)

from cuenta_corriente import Cuenta_Corriente


# ==========================================
# CONFIGURACIÓN DE FLASK
# ==========================================

app = Flask(__name__)

# Crear y actualizar las tablas al iniciar la aplicación.

crear_tablas()


# ==========================================
# RESPUESTAS JSON
# ==========================================

def respuesta_error(mensaje, codigo=400):
    """
    Genera una respuesta JSON cuando ocurre un error.
    """

    return jsonify({
        "error": mensaje
    }), codigo


def respuesta_exito(mensaje, codigo=200):
    """
    Genera una respuesta JSON cuando una operación
    se realiza correctamente.
    """

    return jsonify({
        "mensaje": mensaje
    }), codigo


# ==========================================
# PÁGINA PRINCIPAL
# ==========================================

@app.route("/")
def inicio():

    return render_template("index.html")


# ==========================================
# API - CONSULTAR CUENTAS CORRIENTES
# ==========================================

@app.route("/api/cuentas", methods=["GET"])
def listar_cuentas():

    try:

        with conectar_bd() as conexion:

            cursor = conexion.cursor()

            # Consultar las cuentas sin exponer las claves.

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

        cuentas = []

        # Convertir los registros en diccionarios.

        for registro in registros:

            cuentas.append({

                "numero": int(registro[0]),

                "rut": registro[1],

                "titular": registro[2],

                "saldo": registro[3]

            })

        return jsonify(cuentas)

    except Exception:

        app.logger.exception(
            "Error al consultar las cuentas."
        )

        return respuesta_error(
            "No se pudieron consultar las cuentas.",
            500
        )


# ==========================================
# API - CREAR CUENTA CORRIENTE
# ==========================================

@app.route("/api/cuentas", methods=["POST"])
def crear_cuenta():

    try:

        datos = request.get_json(silent=True) or {}

        # Obtener los datos enviados desde JavaScript.

        numero = int(datos.get("numero", 0))

        rut = str(datos.get("rut", "")).strip()

        titular = str(datos.get("titular", "")).strip()

        saldo = float(datos.get("saldo", 0))

        clave = datos.get("clave")


        # VALIDAR DATOS

        if numero <= 0:

            return respuesta_error(
                "El número de cuenta debe ser mayor que cero."
            )

        if not rut or not titular:

            return respuesta_error(
                "Debe completar los campos obligatorios."
            )

        if saldo < 0:

            return respuesta_error(
                "El saldo inicial no puede ser negativo."
            )


        # VERIFICAR SI LA CUENTA YA EXISTE

        with conectar_bd() as conexion:

            cursor = conexion.cursor()

            cursor.execute("""
                SELECT numeroCtaCte
                FROM CtaCte
                WHERE numeroCtaCte = ?
            """, (numero,))

            if cursor.fetchone():

                return respuesta_error(
                    "El número de cuenta ya existe.",
                    409
                )


            # INSERTAR NUEVA CUENTA CORRIENTE

            cursor.execute("""
                INSERT INTO CtaCte (
                    numeroCtaCte,
                    rutTitularCta,
                    nomTitularCta,
                    saldoCta,
                    Clave
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                numero,
                rut,
                titular,
                saldo,
                clave
            ))

            conexion.commit()

        return respuesta_exito(
            "Cuenta corriente creada correctamente.",
            201
        )

    except (ValueError, TypeError):

        return respuesta_error(
            "Los datos ingresados no son válidos."
        )

    except Exception:

        app.logger.exception(
            "Error al crear la cuenta."
        )

        return respuesta_error(
            "No se pudo crear la cuenta.",
            500
        )


# ==========================================
# API - EDITAR CUENTA CORRIENTE
# ==========================================

@app.route("/api/cuentas/<int:numero>", methods=["PUT"])
def editar_cuenta(numero):

    try:

        datos = request.get_json(silent=True) or {}

        rut = str(datos.get("rut", "")).strip()

        titular = str(datos.get("titular", "")).strip()


        # VALIDAR DATOS OBLIGATORIOS

        if not rut or not titular:

            return respuesta_error(
                "Debe completar todos los campos."
            )


        # ACTUALIZAR REGISTRO EN SQLITE

        with conectar_bd() as conexion:

            cursor = conexion.cursor()

            cursor.execute("""
                UPDATE CtaCte
                SET
                    rutTitularCta = ?,
                    nomTitularCta = ?
                WHERE numeroCtaCte = ?
            """, (
                rut,
                titular,
                numero
            ))


            # VERIFICAR SI LA CUENTA EXISTE

            if cursor.rowcount == 0:

                return respuesta_error(
                    "La cuenta corriente no existe.",
                    404
                )

            conexion.commit()

        return respuesta_exito(
            "Cuenta actualizada correctamente."
        )

    except Exception:

        app.logger.exception(
            "Error al actualizar la cuenta."
        )

        return respuesta_error(
            "No se pudo actualizar la cuenta.",
            500
        )


# ==========================================
# API - ELIMINAR CUENTA CORRIENTE
# ==========================================

@app.route("/api/cuentas/<int:numero>", methods=["DELETE"])
def eliminar_cuenta(numero):

    try:

        with conectar_bd() as conexion:

            cursor = conexion.cursor()


            # VERIFICAR SI LA CUENTA EXISTE

            cursor.execute("""
                SELECT numeroCtaCte
                FROM CtaCte
                WHERE numeroCtaCte = ?
            """, (numero,))

            if cursor.fetchone() is None:

                return respuesta_error(
                    "La cuenta corriente no existe.",
                    404
                )


            # VERIFICAR SI TIENE MOVIMIENTOS ASOCIADOS

            cursor.execute("""
                SELECT COUNT(*)
                FROM Movimientos
                WHERE CtaCte_numeroCtaCte = ?
            """, (numero,))

            cantidad_movimientos = cursor.fetchone()[0]


            # IMPEDIR ELIMINAR CUENTAS CON MOVIMIENTOS

            if cantidad_movimientos > 0:

                return respuesta_error(
                    "No se puede eliminar una cuenta que tiene movimientos asociados.",
                    409
                )


            # ELIMINAR CUENTA

            cursor.execute("""
                DELETE FROM CtaCte
                WHERE numeroCtaCte = ?
            """, (numero,))

            conexion.commit()

        return respuesta_exito(
            "Cuenta eliminada correctamente."
        )

    except Exception:

        app.logger.exception(
            "Error al eliminar la cuenta."
        )

        return respuesta_error(
            "No se pudo eliminar la cuenta.",
            500
        )


# ==========================================
# REQ02 - CONSULTAR MOVIMIENTOS CON FECHA
# ==========================================

@app.route("/api/movimientos", methods=["GET"])
def listar_movimientos():

    try:

        with conectar_bd() as conexion:

            cursor = conexion.cursor()

            # Consultar todos los movimientos incluyendo
            # el nuevo campo Fecha.

            cursor.execute("""
                SELECT
                    idMovimientos,
                    CtaCte_numeroCtaCte,
                    tipoMovimiento,
                    monto,
                    Fecha
                FROM Movimientos
                ORDER BY idMovimientos DESC
            """)

            registros = cursor.fetchall()

        movimientos = []

        # Convertir los registros en diccionarios.

        for registro in registros:

            movimientos.append({

                "id": registro[0],

                "numero": int(registro[1]),

                "tipo": (
                    "Abono"
                    if registro[2] == 0
                    else "Cargo"
                ),

                "monto": registro[3],

                "fecha": registro[4]

            })

        return jsonify(movimientos)

    except Exception:

        app.logger.exception(
            "Error al consultar los movimientos."
        )

        return respuesta_error(
            "No se pudieron consultar los movimientos.",
            500
        )


# ==========================================
# REQ02 - REGISTRAR ABONOS Y CARGOS
# ==========================================

@app.route("/api/movimientos", methods=["POST"])
def registrar_movimiento():

    try:

        datos = request.get_json(silent=True) or {}

        # Obtener datos enviados desde el formulario.

        numero = int(datos.get("numero", 0))

        tipo = str(datos.get("tipo", "")).lower()

        monto = float(datos.get("monto", 0))


        # VALIDAR NÚMERO DE CUENTA

        if numero <= 0:

            return respuesta_error(
                "Debe seleccionar una cuenta válida."
            )


        # VALIDAR MONTO

        if monto <= 0:

            return respuesta_error(
                "El monto debe ser mayor que cero."
            )


        # VALIDAR TIPO DE MOVIMIENTO

        if tipo not in ("abono", "cargo"):

            return respuesta_error(
                "El tipo de movimiento no es válido."
            )


        # BUSCAR CUENTA CORRIENTE

        cuenta = Cuenta_Corriente.buscar_cuenta(numero)

        if cuenta is None:

            return respuesta_error(
                "La cuenta corriente no existe.",
                404
            )


        # REGISTRAR ABONO

        if tipo == "abono":

            cuenta.abonar(monto)


        # REGISTRAR CARGO

        elif tipo == "cargo":

            cuenta.cargar(monto)


        # Los métodos abonar() y cargar() registran
        # automáticamente la fecha actual.

        return respuesta_exito(
            "Movimiento registrado correctamente.",
            201
        )

    except (ValueError, TypeError) as error:

        return respuesta_error(str(error))

    except Exception:

        app.logger.exception(
            "Error al registrar el movimiento."
        )

        return respuesta_error(
            "No se pudo registrar el movimiento.",
            500
        )


# ==========================================
# EXPORTAR CUENTAS EN FORMATO CSV
# ==========================================

@app.route("/exportar/cuentas", methods=["GET"])
def descargar_cuentas_csv():

    try:

        archivo = exportar_csv("CtaCte")

        return send_file(

            archivo,

            as_attachment=True,

            download_name="reporte_cuentas.csv",

            mimetype="text/csv"

        )

    except Exception:

        app.logger.exception(
            "Error al exportar cuentas CSV."
        )

        return respuesta_error(
            "No se pudo generar el reporte CSV.",
            500
        )


# ==========================================
# EXPORTAR MOVIMIENTOS EN FORMATO CSV
# ==========================================

@app.route("/exportar/movimientos", methods=["GET"])
def descargar_movimientos_csv():

    try:

        archivo = exportar_csv("Movimientos")

        return send_file(

            archivo,

            as_attachment=True,

            download_name="reporte_movimientos.csv",

            mimetype="text/csv"

        )

    except Exception:

        app.logger.exception(
            "Error al exportar movimientos CSV."
        )

        return respuesta_error(
            "No se pudo generar el reporte CSV.",
            500
        )


# ==========================================
# EXPORTAR CUENTAS EN FORMATO EXCEL
# ==========================================

@app.route("/exportar/cuentas/excel", methods=["GET"])
def descargar_cuentas_excel():

    try:

        archivo = exportar_excel("CtaCte")

        return send_file(

            archivo,

            as_attachment=True,

            download_name="reporte_cuentas.xlsx",

            mimetype=(
                "application/vnd.openxmlformats-"
                "officedocument.spreadsheetml.sheet"
            )

        )

    except Exception:

        app.logger.exception(
            "Error al exportar cuentas Excel."
        )

        return respuesta_error(
            "No se pudo generar el reporte Excel.",
            500
        )


# ==========================================
# EXPORTAR TODOS LOS MOVIMIENTOS EN EXCEL
# ==========================================

@app.route("/exportar/movimientos/excel", methods=["GET"])
def descargar_movimientos_excel():

    try:

        archivo = exportar_excel("Movimientos")

        return send_file(

            archivo,

            as_attachment=True,

            download_name="reporte_movimientos.xlsx",

            mimetype=(
                "application/vnd.openxmlformats-"
                "officedocument.spreadsheetml.sheet"
            )

        )

    except Exception:

        app.logger.exception(
            "Error al exportar movimientos Excel."
        )

        return respuesta_error(
            "No se pudo generar el reporte Excel.",
            500
        )


# ==========================================
# REQ03 - EXPORTAR MOVIMIENTOS FILTRADOS
# ==========================================

@app.route(
    "/exportar/movimientos/filtrado",
    methods=["GET"]
)
def descargar_movimientos_filtrados():

    """
    Recibe un número de cuenta, una fecha inicial
    y una fecha final para generar un reporte Excel.
    """

    try:

        # ==========================================
        # RECIBIR PARÁMETROS DESDE JAVASCRIPT
        # ==========================================

        numero_cuenta = request.args.get("numero")

        fecha_desde = request.args.get("fecha_desde")

        fecha_hasta = request.args.get("fecha_hasta")


        # ==========================================
        # VALIDAR CAMPOS OBLIGATORIOS
        # ==========================================

        if not numero_cuenta:

            return respuesta_error(
                "Debe seleccionar una cuenta corriente."
            )

        if not fecha_desde:

            return respuesta_error(
                "Debe seleccionar la fecha desde."
            )

        if not fecha_hasta:

            return respuesta_error(
                "Debe seleccionar la fecha hasta."
            )


        # ==========================================
        # EJECUTAR MÉTODO DEL REQ03
        # ==========================================

        archivo = ExportarMovimientos(

            numero_cuenta,

            fecha_desde,

            fecha_hasta

        )


        # ==========================================
        # GENERAR NOMBRE DEL ARCHIVO
        # ==========================================

        nombre_archivo = (
            f"movimientos_cuenta_{int(numero_cuenta)}_"
            f"{fecha_desde}_"
            f"{fecha_hasta}.xlsx"
        )


        # ==========================================
        # ENVIAR ARCHIVO EXCEL AL NAVEGADOR
        # ==========================================

        return send_file(

            archivo,

            as_attachment=True,

            download_name=nombre_archivo,

            mimetype=(
                "application/vnd.openxmlformats-"
                "officedocument.spreadsheetml.sheet"
            )

        )


    # CONTROLAR ERRORES DE VALIDACIÓN

    except ValueError as error:

        return respuesta_error(str(error))


    # CONTROLAR ERRORES DEL SERVIDOR

    except Exception:

        app.logger.exception(
            "Error al generar el reporte filtrado."
        )

        return respuesta_error(
            "No se pudo generar el reporte de movimientos filtrados.",
            500
        )


# ==========================================
# REQ04 - EXPORTAR CUENTAS EN ARCHIVO BINARIO
# ==========================================

@app.route("/exportar/cuentas/binario", methods=["GET"])
def descargar_cuentas_binario():

    """
    Genera un archivo binario con todas las cuentas
    corrientes, excluyendo el campo Clave.
    """

    try:

        # Ejecutar el método definido en database.py.

        archivo = ReporteCuentas()


        # Enviar archivo binario al navegador.

        return send_file(

            archivo,

            as_attachment=True,

            download_name="reporte_cuentas.dat",

            mimetype="application/octet-stream"

        )

    except Exception:

        app.logger.exception(
            "Error al generar reporte binario."
        )

        return respuesta_error(
            "No se pudo generar el reporte binario de cuentas.",
            500
        )


# ==========================================
# INICIAR SERVIDOR FLASK
# ==========================================

if __name__ == "__main__":

    print("=" * 55)

    print("SISTEMA DE CUENTAS CORRIENTES")

    print("Evaluación Programación Aplicada - Unidad 3")

    print("=" * 55)

    print("Servidor: http://127.0.0.1:5001")

    print("Base de datos: SQLite")

    print("Reportes CSV: disponibles")

    print("Reportes Excel: disponibles")

    print("REQ03 - Reportes filtrados: disponible")

    print("REQ04 - Reporte binario: disponible")

    print("=" * 55)

    app.run(

        host="127.0.0.1",

        port=5001,

        debug=True

    )