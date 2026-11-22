import sqlite3

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    Response
)

from database import (
    conectar_bd,
    crear_tablas,
    exportar_csv
)


# ============================================================
# CONFIGURACIÓN DE FLASK
# ============================================================

app = Flask(__name__)

# Verificar y crear las tablas si no existen
crear_tablas()


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def obtener_datos():
    """Obtiene los datos JSON enviados desde JavaScript."""

    datos = request.get_json(silent=True)

    if not isinstance(datos, dict):
        raise ValueError("Debe enviar datos JSON válidos.")

    return datos


def validar_numero(valor):
    """Valida el número de cuenta."""

    if isinstance(valor, bool):
        raise ValueError("Número de cuenta inválido.")

    texto = str(valor)

    if not texto.isdigit():
        raise ValueError("Ingrese un número de cuenta válido.")

    numero = int(texto)

    if numero <= 0:
        raise ValueError("El número de cuenta debe ser positivo.")

    return numero


def validar_monto(valor, permitir_cero=False):
    """Valida los montos ingresados."""

    if isinstance(valor, bool):
        raise ValueError("Monto inválido.")

    texto = str(valor)

    if not texto.isdigit():
        raise ValueError("Ingrese un monto entero válido.")

    monto = int(texto)

    if permitir_cero:

        if monto < 0:
            raise ValueError("El monto no puede ser negativo.")

    else:

        if monto <= 0:
            raise ValueError("El monto debe ser mayor que cero.")

    return monto


def respuesta_error(mensaje, codigo=400):
    """Devuelve un error en formato JSON."""

    return jsonify({
        "error": str(mensaje)
    }), codigo


# ============================================================
# PÁGINA PRINCIPAL
# ============================================================

@app.route("/")
def inicio():

    return render_template("index.html")


# ============================================================
# CONSULTAR CUENTAS CORRIENTES
# ============================================================

@app.route("/api/cuentas", methods=["GET"])
def consultar_cuentas():

    try:

        with conectar_bd() as conexion:

            registros = conexion.execute("""
                SELECT
                    numeroCtaCte,
                    rutTitularCta,
                    nomTitularCta,
                    saldoCta
                FROM CtaCte
                ORDER BY numeroCtaCte
            """).fetchall()

        cuentas = []

        for registro in registros:

            cuentas.append({
                "numero": int(registro[0]),
                "rut": registro[1],
                "titular": registro[2],
                "saldo": registro[3]
            })

        return jsonify(cuentas)

    except sqlite3.Error:

        app.logger.exception("Error al consultar cuentas")

        return respuesta_error(
            "No se pudieron consultar las cuentas.",
            500
        )


# ============================================================
# CREAR CUENTA CORRIENTE
# ============================================================

@app.route("/api/cuentas", methods=["POST"])
def crear_cuenta():

    try:

        datos = obtener_datos()

        numero = validar_numero(datos.get("numero"))

        rut = str(datos.get("rut") or "").strip()

        titular = str(datos.get("titular") or "").strip()

        saldo = validar_monto(
            datos.get("saldo"),
            permitir_cero=True
        )

        if not rut or not titular:

            raise ValueError(
                "El RUT y el titular son obligatorios."
            )

        with conectar_bd() as conexion:

            conexion.execute("""
                INSERT INTO CtaCte (
                    numeroCtaCte,
                    rutTitularCta,
                    nomTitularCta,
                    saldoCta
                )
                VALUES (?, ?, ?, ?)
            """, (
                numero,
                rut,
                titular,
                saldo
            ))

        return jsonify({
            "mensaje": "Cuenta creada correctamente.",
            "numero": numero
        }), 201

    except ValueError as error:

        return respuesta_error(error)

    except sqlite3.IntegrityError:

        return respuesta_error(
            "Ya existe una cuenta con ese número.",
            409
        )

    except sqlite3.Error:

        app.logger.exception("Error al crear cuenta")

        return respuesta_error(
            "No se pudo registrar la cuenta.",
            500
        )


# ============================================================
# EDITAR CUENTA CORRIENTE
# ============================================================

@app.route("/api/cuentas/<int:numero>", methods=["PUT"])
def editar_cuenta(numero):

    try:

        datos = obtener_datos()

        rut = str(datos.get("rut") or "").strip()

        titular = str(datos.get("titular") or "").strip()

        if not rut or not titular:

            raise ValueError(
                "Debe completar todos los campos."
            )

        with conectar_bd() as conexion:

            cursor = conexion.execute("""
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

            if cursor.rowcount == 0:

                return respuesta_error(
                    "La cuenta no existe.",
                    404
                )

        return jsonify({
            "mensaje": "Cuenta actualizada correctamente."
        })

    except ValueError as error:

        return respuesta_error(error)

    except sqlite3.Error:

        app.logger.exception("Error al editar cuenta")

        return respuesta_error(
            "No se pudo actualizar la cuenta.",
            500
        )


# ============================================================
# ELIMINAR CUENTA CORRIENTE
# ============================================================

@app.route("/api/cuentas/<int:numero>", methods=["DELETE"])
def eliminar_cuenta(numero):

    try:

        with conectar_bd() as conexion:

            cuenta = conexion.execute("""
                SELECT numeroCtaCte
                FROM CtaCte
                WHERE numeroCtaCte = ?
            """, (numero,)).fetchone()

            if cuenta is None:

                return respuesta_error(
                    "La cuenta no existe.",
                    404
                )

            movimientos = conexion.execute("""
                SELECT COUNT(*)
                FROM Movimientos
                WHERE CtaCte_numeroCtaCte = ?
            """, (numero,)).fetchone()[0]

            if movimientos > 0:

                return respuesta_error(
                    "No se puede eliminar una cuenta "
                    "con movimientos registrados."
                )

            conexion.execute("""
                DELETE FROM CtaCte
                WHERE numeroCtaCte = ?
            """, (numero,))

        return jsonify({
            "mensaje": "Cuenta eliminada correctamente."
        })

    except sqlite3.Error:

        app.logger.exception("Error al eliminar cuenta")

        return respuesta_error(
            "No se pudo eliminar la cuenta.",
            500
        )


# ============================================================
# CONSULTAR MOVIMIENTOS
# ============================================================

@app.route("/api/movimientos", methods=["GET"])
def consultar_movimientos():

    try:

        with conectar_bd() as conexion:

            registros = conexion.execute("""
                SELECT
                    idMovimientos,
                    CtaCte_numeroCtaCte,
                    tipoMovimiento,
                    monto
                FROM Movimientos
                ORDER BY idMovimientos DESC
            """).fetchall()

        movimientos = []

        for registro in registros:

            movimientos.append({
                "id": int(registro[0]),
                "numero": int(registro[1]),
                "tipo": (
                    "Abono"
                    if registro[2] == 0
                    else "Cargo"
                ),
                "monto": registro[3]
            })

        return jsonify(movimientos)

    except sqlite3.Error:

        app.logger.exception("Error al consultar movimientos")

        return respuesta_error(
            "No se pudieron consultar los movimientos.",
            500
        )


# ============================================================
# REGISTRAR MOVIMIENTO
# ============================================================

@app.route("/api/movimientos", methods=["POST"])
def registrar_movimiento():

    try:

        datos = obtener_datos()

        numero = validar_numero(datos.get("numero"))

        tipo = str(
            datos.get("tipo") or ""
        ).strip().lower()

        monto = validar_monto(datos.get("monto"))

        if tipo not in ["abono", "cargo"]:

            raise ValueError(
                "El tipo de movimiento no es válido."
            )

        # 0 = Abono
        # 1 = Cargo

        tipo_bd = 0 if tipo == "abono" else 1

        with conectar_bd() as conexion:

            # --------------------------------------------
            # CONSULTAR SALDO ACTUAL
            # --------------------------------------------

            cuenta = conexion.execute("""
                SELECT saldoCta
                FROM CtaCte
                WHERE numeroCtaCte = ?
            """, (numero,)).fetchone()

            if cuenta is None:

                return respuesta_error(
                    "La cuenta corriente no existe.",
                    404
                )

            saldo_actual = cuenta[0]

            # --------------------------------------------
            # CALCULAR NUEVO SALDO
            # --------------------------------------------

            if tipo == "abono":

                nuevo_saldo = saldo_actual + monto

            else:

                if monto > saldo_actual:

                    return respuesta_error(
                        "Saldo insuficiente para realizar el cargo."
                    )

                nuevo_saldo = saldo_actual - monto

            # --------------------------------------------
            # ACTUALIZAR SALDO
            # --------------------------------------------

            conexion.execute("""
                UPDATE CtaCte
                SET saldoCta = ?
                WHERE numeroCtaCte = ?
            """, (
                nuevo_saldo,
                numero
            ))

            # --------------------------------------------
            # REGISTRAR MOVIMIENTO EN SQLITE
            # --------------------------------------------

            conexion.execute("""
                INSERT INTO Movimientos (
                    CtaCte_numeroCtaCte,
                    tipoMovimiento,
                    monto
                )
                VALUES (?, ?, ?)
            """, (
                numero,
                tipo_bd,
                monto
            ))

        return jsonify({
            "mensaje": "Movimiento registrado correctamente.",
            "nuevo_saldo": nuevo_saldo
        }), 201

    except ValueError as error:

        return respuesta_error(error)

    except sqlite3.Error:

        app.logger.exception("Error al registrar movimiento")

        return respuesta_error(
            "No se pudo registrar el movimiento.",
            500
        )


# ============================================================
#- EXPORTAR CUENTAS A CSV
# ============================================================

@app.route("/exportar/cuentas", methods=["GET"])
def descargar_cuentas():

    try:

        contenido = exportar_csv("CtaCte")

        return Response(
            "\ufeff" + contenido,
            content_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition":
                    "attachment; filename=reporte_cuentas.csv"
            }
        )

    except (ValueError, sqlite3.Error):

        app.logger.exception("Error al exportar cuentas")

        return respuesta_error(
            "No se pudo exportar el reporte de cuentas.",
            500
        )


# ============================================================
#  - EXPORTAR MOVIMIENTOS A CSV
# ============================================================

@app.route("/exportar/movimientos", methods=["GET"])
def descargar_movimientos():

    try:

        contenido = exportar_csv("Movimientos")

        return Response(
            "\ufeff" + contenido,
            content_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition":
                    "attachment; filename=reporte_movimientos.csv"
            }
        )

    except (ValueError, sqlite3.Error):

        app.logger.exception("Error al exportar movimientos")

        return respuesta_error(
            "No se pudo exportar el reporte de movimientos.",
            500
        )


# ============================================================
# EJECUTAR APLICACIÓN
# ============================================================

if __name__ == "__main__":

    print("==========================================")
    print(" SISTEMA DE CUENTAS CORRIENTES")
    print(" Base de datos SQLite conectada")
    print("==========================================")

    app.run(host="127.0.0.1", port=5001, debug=True)