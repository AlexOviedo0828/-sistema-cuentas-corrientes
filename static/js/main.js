document.addEventListener("DOMContentLoaded", () => {

    const tablaCuentas = document.getElementById("tablaCuentas");
    const tablaMovimientos = document.getElementById("tablaMovimientos");

    const totalCuentas = document.getElementById("totalCuentas");
    const totalAbonos = document.getElementById("totalAbonos");
    const totalCargos = document.getElementById("totalCargos");

    const formCrearCuenta = document.getElementById("formCrearCuenta");
    const formMovimiento = document.getElementById("formMovimiento");

    const selectCuentas = document.getElementById("movNumeroCuenta");

    const btnEditarCuenta = document.getElementById("btnEditarCuenta");
    const btnEliminarCuenta = document.getElementById("btnEliminarCuenta");

    const btnExportarCuentas = document.getElementById("btnExportarCuentas");
    const btnExportarMovimientos = document.getElementById("btnExportarMovimientos");

    const btnMenu = document.getElementById("btnMenu");
    const sidebar = document.getElementById("sidebar");

    let cuentaSeleccionada = null;
    let cuentasRegistradas = [];


    // ==========================================
    // FORMATO DE MONEDA CHILENA
    // ==========================================

    function formatoMoneda(valor) {

        return new Intl.NumberFormat("es-CL", {
            style: "currency",
            currency: "CLP",
            maximumFractionDigits: 0
        }).format(valor);

    }



    // COMUNICACIÓN CON FLASK

    async function solicitarAPI(url, opciones = {}) {

        const respuesta = await fetch(url, opciones);

        let datos;

        try {

            datos = await respuesta.json();

        } catch {

            throw new Error(
                "No se pudo interpretar la respuesta del servidor."
            );

        }

        if (!respuesta.ok) {

            throw new Error(
                datos.error || "Ocurrió un error en el servidor."
            );

        }

        return datos;

    }


    // ==========================================
    // ALERTAS SWEETALERT2
    // ==========================================

    function mostrarError(mensaje) {

        return Swal.fire({

            icon: "error",
            title: "Error",
            text: mensaje,
            confirmButtonColor: "#1260c4"

        });

    }


    function mostrarExito(mensaje) {

        return Swal.fire({

            icon: "success",
            title: "Operación exitosa",
            text: mensaje,
            confirmButtonColor: "#1260c4"

        });

    }



    // CONSULTAR CUENTAS


    async function cargarCuentas() {

        try {

            const cuentas = await solicitarAPI("/api/cuentas");

            cuentasRegistradas = cuentas;

            tablaCuentas.innerHTML = "";
            selectCuentas.innerHTML = "";

            const opcionInicial = document.createElement("option");

            opcionInicial.value = "";
            opcionInicial.textContent = "Seleccione una cuenta";

            selectCuentas.appendChild(opcionInicial);

            totalCuentas.textContent = cuentas.length;

            // Verificar si la cuenta seleccionada existe
            const cuentaExiste = cuentas.some(
                cuenta => cuenta.numero === cuentaSeleccionada
            );

            if (!cuentaExiste) {
                cuentaSeleccionada = null;
            }

            // SIN CUENTAS REGISTRADAS
            if (cuentas.length === 0) {

                tablaCuentas.innerHTML = `
                    <tr>
                        <td colspan="3">
                            <div class="empty-state">
                                <i class="bi bi-inbox"></i>
                                <p>No hay cuentas registradas.</p>
                            </div>
                        </td>
                    </tr>
                `;

                actualizarBotones();

                return;

            }

            // MOSTRAR CUENTAS
            cuentas.forEach(cuenta => {

                const fila = document.createElement("tr");

                // Mantener selección visual
                if (cuenta.numero === cuentaSeleccionada) {

                    fila.classList.add("table-active");

                }

                const columnaNumero = document.createElement("td");
                columnaNumero.textContent = cuenta.numero;

                const columnaTitular = document.createElement("td");
                columnaTitular.textContent = cuenta.titular;

                const columnaSaldo = document.createElement("td");
                columnaSaldo.textContent = formatoMoneda(cuenta.saldo);

                fila.appendChild(columnaNumero);
                fila.appendChild(columnaTitular);
                fila.appendChild(columnaSaldo);

                fila.style.cursor = "pointer";

                // SELECCIONAR CUENTA
                fila.addEventListener("click", () => {

                    cuentaSeleccionada = cuenta.numero;

                    document.querySelectorAll(
                        "#tablaCuentas tr"
                    ).forEach(elemento => {

                        elemento.classList.remove("table-active");

                    });

                    fila.classList.add("table-active");

                    actualizarBotones();

                });

                tablaCuentas.appendChild(fila);

                // AGREGAR CUENTA AL SELECTOR
                const opcion = document.createElement("option");

                opcion.value = cuenta.numero;

                opcion.textContent =
                    `${cuenta.numero} - ${cuenta.titular}`;

                selectCuentas.appendChild(opcion);

            });

            actualizarBotones();

        } catch (error) {

            mostrarError(error.message);

        }

    }



    // HABILITAR BOTONES EDITAR Y ELIMINAR


    function actualizarBotones() {

        const seleccionValida = cuentasRegistradas.some(
            cuenta => cuenta.numero === cuentaSeleccionada
        );

        btnEditarCuenta.disabled = !seleccionValida;
        btnEliminarCuenta.disabled = !seleccionValida;

    }



    // CREAR CUENTA CORRIENTE


    formCrearCuenta.addEventListener("submit", async (evento) => {

        evento.preventDefault();

        const numero = document.getElementById("cuentaNumero").value;

        const rut = document.getElementById("cuentaRut").value.trim();

        const titular = document.getElementById("cuentaTitular").value.trim();

        const saldo = Number(
            document.getElementById("cuentaSaldo").value
        );

        // VALIDACIONES
        if (!/^[1-9]\d*$/.test(numero)) {

            mostrarError("Ingrese un número de cuenta válido.");
            return;

        }

        if (!rut || !titular) {

            mostrarError("Debe completar todos los campos.");
            return;

        }

        if (!Number.isSafeInteger(saldo) || saldo < 0) {

            mostrarError(
                "El saldo inicial debe ser un número entero igual o mayor que cero."
            );

            return;

        }

        const datos = {
            numero,
            rut,
            titular,
            saldo
        };

        try {

            await solicitarAPI("/api/cuentas", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(datos)

            });

            // CERRAR MODAL
            const elementoModal = document.getElementById(
                "modalCrearCuenta"
            );

            const modal = bootstrap.Modal.getInstance(elementoModal);

            if (modal) {
                modal.hide();
            }

            // LIMPIAR FORMULARIO
            formCrearCuenta.reset();

            // ACTUALIZAR CUENTAS
            await cargarCuentas();

            await mostrarExito(
                "La cuenta corriente fue registrada correctamente."
            );

        } catch (error) {

            mostrarError(error.message);

        }

    });



    // EDITAR CUENTA CORRIENTE


    btnEditarCuenta.addEventListener("click", async () => {

        const cuenta = cuentasRegistradas.find(
            item => item.numero === cuentaSeleccionada
        );

        if (!cuenta) {

            mostrarError("Seleccione una cuenta para editar.");
            return;

        }

        const resultado = await Swal.fire({

            title: "Editar cuenta corriente",

            html: `
                <div class="text-start">

                    <label class="form-label">
                        Número de cuenta
                    </label>

                    <input
                        type="text"
                        id="editarNumero"
                        class="form-control mb-3"
                        disabled
                    >

                    <label class="form-label">
                        RUT del titular
                    </label>

                    <input
                        type="text"
                        id="editarRut"
                        class="form-control mb-3"
                        maxlength="12"
                    >

                    <label class="form-label">
                        Nombre del titular
                    </label>

                    <input
                        type="text"
                        id="editarTitular"
                        class="form-control"
                        maxlength="105"
                    >

                </div>
            `,

            didOpen: () => {

                document.getElementById("editarNumero").value =
                    cuenta.numero;

                document.getElementById("editarRut").value =
                    cuenta.rut;

                document.getElementById("editarTitular").value =
                    cuenta.titular;

            },

            showCancelButton: true,

            confirmButtonText: "Guardar cambios",
            cancelButtonText: "Cancelar",

            confirmButtonColor: "#1260c4",

            preConfirm: () => {

                const rut = document.getElementById(
                    "editarRut"
                ).value.trim();

                const titular = document.getElementById(
                    "editarTitular"
                ).value.trim();

                if (!rut || !titular) {

                    Swal.showValidationMessage(
                        "Debe completar todos los campos."
                    );

                    return false;

                }

                return {
                    rut,
                    titular
                };

            }

        });

        if (!resultado.isConfirmed) {
            return;
        }

        try {

            await solicitarAPI(
                `/api/cuentas/${cuenta.numero}`, {
                    method: "PUT",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(resultado.value)
                }
            );

            await cargarCuentas();

            await mostrarExito(
                "Los datos de la cuenta fueron actualizados correctamente."
            );

        } catch (error) {

            mostrarError(error.message);

        }

    });



    // ELIMINAR CUENTA CORRIENTE


    btnEliminarCuenta.addEventListener("click", async () => {

        const cuenta = cuentasRegistradas.find(
            item => item.numero === cuentaSeleccionada
        );

        if (!cuenta) {

            mostrarError("Seleccione una cuenta para eliminar.");
            return;

        }

        const confirmacion = await Swal.fire({

            title: "¿Eliminar cuenta?",

            html: `
                <p>Está a punto de eliminar la cuenta:</p>
                <strong id="numeroEliminar"></strong>
                <p class="mt-2">
                    Esta acción no se puede deshacer.
                </p>
            `,

            didOpen: () => {

                document.getElementById("numeroEliminar")
                    .textContent = cuenta.numero;

            },

            icon: "warning",

            showCancelButton: true,

            confirmButtonText: "Sí, eliminar",
            cancelButtonText: "Cancelar",

            confirmButtonColor: "#dc3545",
            cancelButtonColor: "#64748b"

        });

        if (!confirmacion.isConfirmed) {
            return;
        }

        try {

            await solicitarAPI(
                `/api/cuentas/${cuenta.numero}`, {
                    method: "DELETE"
                }
            );

            cuentaSeleccionada = null;

            await cargarCuentas();

            await mostrarExito(
                "La cuenta fue eliminada correctamente."
            );

        } catch (error) {

            mostrarError(error.message);

        }

    });



    // CONSULTAR MOVIMIENTOS


    async function cargarMovimientos() {

        try {

            const movimientos = await solicitarAPI(
                "/api/movimientos"
            );

            tablaMovimientos.innerHTML = "";

            let sumaAbonos = 0;
            let sumaCargos = 0;

            if (movimientos.length === 0) {

                tablaMovimientos.innerHTML = `
                    <tr>
                        <td colspan="4">
                            <div class="empty-state">
                                <i class="bi bi-clock-history"></i>
                                <p>No existen movimientos registrados.</p>
                            </div>
                        </td>
                    </tr>
                `;

            }

            movimientos.forEach(movimiento => {

                // CALCULAR ESTADÍSTICAS
                if (movimiento.tipo === "Abono") {

                    sumaAbonos += movimiento.monto;

                } else if (movimiento.tipo === "Cargo") {

                    sumaCargos += movimiento.monto;

                }

                const fila = document.createElement("tr");

                const columnaId = document.createElement("td");
                columnaId.textContent = movimiento.id;

                const columnaNumero = document.createElement("td");
                columnaNumero.textContent = movimiento.numero;

                const columnaTipo = document.createElement("td");

                const etiqueta = document.createElement("span");

                etiqueta.className = movimiento.tipo === "Abono" ?
                    "badge-abono" :
                    "badge-cargo";

                etiqueta.textContent = movimiento.tipo;

                columnaTipo.appendChild(etiqueta);

                const columnaMonto = document.createElement("td");

                columnaMonto.textContent = formatoMoneda(
                    movimiento.monto
                );

                fila.appendChild(columnaId);
                fila.appendChild(columnaNumero);
                fila.appendChild(columnaTipo);
                fila.appendChild(columnaMonto);

                tablaMovimientos.appendChild(fila);

            });

            totalAbonos.textContent = formatoMoneda(sumaAbonos);
            totalCargos.textContent = formatoMoneda(sumaCargos);

        } catch (error) {

            mostrarError(error.message);

        }

    }



    // REGISTRAR MOVIMIENTO


    formMovimiento.addEventListener("submit", async (evento) => {

        evento.preventDefault();

        const numero = selectCuentas.value;

        const tipoSeleccionado = document.querySelector(
            'input[name="tipo"]:checked'
        );

        const tipo = tipoSeleccionado?.value;

        const monto = Number(
            document.getElementById("movMonto").value
        );

        if (!numero) {

            mostrarError("Debe seleccionar una cuenta.");
            return;

        }

        if (!tipo || !["abono", "cargo"].includes(tipo)) {

            mostrarError("Seleccione un tipo de movimiento válido.");
            return;

        }

        if (!Number.isSafeInteger(monto) || monto <= 0) {

            mostrarError(
                "Ingrese un monto entero mayor que cero."
            );

            return;

        }

        const confirmacion = await Swal.fire({

            title: "Confirmar movimiento",

            text: `¿Desea registrar un ${tipo} de ${formatoMoneda(monto)}?`,

            icon: "question",

            showCancelButton: true,

            confirmButtonText: "Sí, registrar",
            cancelButtonText: "Cancelar",

            confirmButtonColor: "#1260c4"

        });

        if (!confirmacion.isConfirmed) {
            return;
        }

        try {

            await solicitarAPI("/api/movimientos", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    numero,
                    tipo,
                    monto
                })

            });

            formMovimiento.reset();

            await Promise.all([
                cargarCuentas(),
                cargarMovimientos()
            ]);

            await mostrarExito(
                "El movimiento fue registrado correctamente."
            );

        } catch (error) {

            mostrarError(error.message);

        }

    });



    // EXPORTAR REPORTES CSV
    // EXPORTAR CUENTAS

    btnExportarCuentas.addEventListener("click", async () => {

        const confirmacion = await Swal.fire({

            title: "Exportar cuentas",

            text: "¿Desea descargar el reporte de cuentas corrientes?",

            icon: "question",

            showCancelButton: true,

            confirmButtonText: "Descargar CSV",
            cancelButtonText: "Cancelar",

            confirmButtonColor: "#1260c4"

        });

        if (confirmacion.isConfirmed) {

            window.location.href = "/exportar/cuentas";

        }

    });


    // EXPORTAR MOVIMIENTOS

    btnExportarMovimientos.addEventListener("click", async () => {

        const confirmacion = await Swal.fire({

            title: "Exportar movimientos",

            text: "¿Desea descargar el historial de movimientos?",

            icon: "question",

            showCancelButton: true,

            confirmButtonText: "Descargar CSV",
            cancelButtonText: "Cancelar",

            confirmButtonColor: "#1260c4"

        });

        if (confirmacion.isConfirmed) {

            window.location.href = "/exportar/movimientos";

        }

    });



    // MENÚ LATERAL RESPONSIVE

    if (btnMenu && sidebar) {

        btnMenu.addEventListener("click", () => {

            const abierto = sidebar.classList.toggle("show");

            btnMenu.setAttribute(
                "aria-expanded",
                String(abierto)
            );

        });

        // Cerrar menú en dispositivos móviles
        sidebar.querySelectorAll(".sidebar-nav .nav-item")
            .forEach(enlace => {

                enlace.addEventListener("click", () => {

                    if (window.innerWidth <= 991) {

                        sidebar.classList.remove("show");

                        btnMenu.setAttribute(
                            "aria-expanded",
                            "false"
                        );

                    }

                });

            });

    }



    // AYUDA DEL SISTEMA


    document.getElementById("btnAyuda")
        .addEventListener("click", (evento) => {

            evento.preventDefault();

            Swal.fire({

                icon: "info",

                title: "Ayuda del sistema",

                html: `
                    <p>Bienvenido al Sistema de Cuentas Corrientes.</p>

                    <p>Desde esta aplicación puede:</p>

                    <ul class="text-start">
                        <li>Crear cuentas corrientes.</li>
                        <li>Consultar los saldos.</li>
                        <li>Editar los datos del titular.</li>
                        <li>Eliminar cuentas sin movimientos.</li>
                        <li>Registrar abonos y cargos.</li>
                        <li>Consultar movimientos.</li>
                        <li>Exportar reportes CSV.</li>
                    </ul>
                `,

                confirmButtonColor: "#1260c4"

            });

        });


    // SALIR DEL SISTEMA

    document.getElementById("btnSalir")
        .addEventListener("click", (evento) => {

            evento.preventDefault();

            Swal.fire({

                title: "Salir del sistema",

                text: "¿Desea salir de la aplicación?",

                icon: "question",

                showCancelButton: true,

                confirmButtonText: "Salir",
                cancelButtonText: "Cancelar",

                confirmButtonColor: "#1260c4"

            }).then(resultado => {

                if (resultado.isConfirmed) {

                    window.location.href = "/";

                }

            });

        });



    // INICIALIZAR SISTEMA


    async function iniciarSistema() {

        await Promise.all([
            cargarCuentas(),
            cargarMovimientos()
        ]);

    }

    iniciarSistema();

});