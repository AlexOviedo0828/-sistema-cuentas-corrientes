import sqlite3

from database import conectar_bd


class Cuenta_Corriente:
    """Representa una cuenta corriente y sus operaciones bancarias."""

    def __init__(
        self,
        numero_cuenta,
        rut_titular,
        nombre_titular,
        saldo_inicial=0
    ):
        """Inicializa una cuenta y la registra en SQLite."""

        # Validaciones
        if not str(numero_cuenta).isdigit() or int(numero_cuenta) <= 0:
            raise ValueError("El número de cuenta debe ser positivo.")

        if not rut_titular or not rut_titular.strip():
            raise ValueError("Debe ingresar el RUT del titular.")

        if not nombre_titular or not nombre_titular.strip():
            raise ValueError("Debe ingresar el nombre del titular.")

        if saldo_inicial < 0:
            raise ValueError("El saldo inicial no puede ser negativo.")

        # Atributos de la cuenta
        self.numero_cuenta = int(numero_cuenta)
        self.rut_titular = rut_titular.strip()
        self.nombre_titular = nombre_titular.strip()
        self.saldo = saldo_inicial

        # Registrar automáticamente la cuenta
        self.registrar_cuenta()

    def registrar_cuenta(self):
        """Guarda la cuenta corriente en la base de datos."""

        try:
            with conectar_bd() as conexion:
                conexion.execute(
                    """
                    INSERT INTO CtaCte (
                        numeroCtaCte,
                        rutTitularCta,
                        nomTitularCta,
                        saldoCta
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        self.numero_cuenta,
                        self.rut_titular,
                        self.nombre_titular,
                        self.saldo
                    )
                )

        except sqlite3.IntegrityError as error:
            raise ValueError(
                "El número de cuenta ya está registrado."
            ) from error

    @classmethod
    def buscar_cuenta(cls, numero_cuenta):
        """Recupera una cuenta existente sin volver a registrarla."""

        with conectar_bd() as conexion:
            cuenta = conexion.execute(
                """
                SELECT
                    numeroCtaCte,
                    rutTitularCta,
                    nomTitularCta,
                    saldoCta
                FROM CtaCte
                WHERE numeroCtaCte = ?
                """,
                (numero_cuenta,)
            ).fetchone()

        if cuenta is None:
            raise ValueError("La cuenta corriente no existe.")

        # Crear el objeto sin ejecutar __init__
        objeto = cls.__new__(cls)

        objeto.numero_cuenta = cuenta[0]
        objeto.rut_titular = cuenta[1]
        objeto.nombre_titular = cuenta[2]
        objeto.saldo = cuenta[3]

        return objeto

    def abonar(self, monto):
        """Registra un abono y aumenta el saldo de la cuenta."""

        if monto <= 0:
            raise ValueError("El monto del abono debe ser positivo.")

        with conectar_bd() as conexion:

            conexion.execute(
                """
                UPDATE CtaCte
                SET saldoCta = saldoCta + ?
                WHERE numeroCtaCte = ?
                """,
                (monto, self.numero_cuenta)
            )

            conexion.execute(
                """
                INSERT INTO Movimientos (
                    CtaCte_numeroCtaCte,
                    tipoMovimiento,
                    monto
                )
                VALUES (?, ?, ?)
                """,
                (self.numero_cuenta, 0, monto)
            )

            self.saldo = conexion.execute(
                """
                SELECT saldoCta
                FROM CtaCte
                WHERE numeroCtaCte = ?
                """,
                (self.numero_cuenta,)
            ).fetchone()[0]

        return self.saldo

    def cargar(self, monto):
        """Registra un cargo y descuenta dinero de la cuenta."""

        if monto <= 0:
            raise ValueError("El monto del cargo debe ser positivo.")

        with conectar_bd() as conexion:

            # Consultar el saldo actual
            saldo_actual = conexion.execute(
                """
                SELECT saldoCta
                FROM CtaCte
                WHERE numeroCtaCte = ?
                """,
                (self.numero_cuenta,)
            ).fetchone()

            if saldo_actual is None:
                raise ValueError("La cuenta corriente no existe.")

            if monto > saldo_actual[0]:
                raise ValueError(
                    "Saldo insuficiente para realizar el cargo."
                )

            conexion.execute(
                """
                UPDATE CtaCte
                SET saldoCta = saldoCta - ?
                WHERE numeroCtaCte = ?
                """,
                (monto, self.numero_cuenta)
            )

            conexion.execute(
                """
                INSERT INTO Movimientos (
                    CtaCte_numeroCtaCte,
                    tipoMovimiento,
                    monto
                )
                VALUES (?, ?, ?)
                """,
                (self.numero_cuenta, 1, monto)
            )

            self.saldo = saldo_actual[0] - monto

        return self.saldo

    def consultar_saldo(self):
        """Consulta el saldo actualizado desde SQLite."""

        with conectar_bd() as conexion:
            resultado = conexion.execute(
                """
                SELECT saldoCta
                FROM CtaCte
                WHERE numeroCtaCte = ?
                """,
                (self.numero_cuenta,)
            ).fetchone()

        if resultado is None:
            raise ValueError("La cuenta corriente no existe.")

        self.saldo = resultado[0]

        return self.saldo