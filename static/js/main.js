// ==========================================
// INICIALIZACIÓN DEL SISTEMA
// ==========================================

document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // VARIABLES GENERALES
    // ==========================================

    let cuentasRegistradas = [];
    let movimientosRegistrados = [];
    let cuentaSeleccionada = null;


    // ==========================================
    // ELEMENTOS DEL DOM
    // ==========================================

    const tablaCuentas = document.getElementById("tablaCuentas");
    const tablaMovimientos = document.getElementById("tablaMovimientos");

    const totalCuentas = document.getElementById("totalCuentas");
    const totalAbonos = document.getElementById("totalAbonos");
    const totalCargos = document.getElementById("totalCargos");

    const formCrearCuenta = document.getElementById("formCrearCuenta");
    const formMovimiento = document.getElementById("formMovimiento");

    const movNumeroCuenta = document.getElementById("movNumeroCuenta");

    const btnEditarCuenta = document.getElementById("btnEditarCuenta");
    const btnEliminarCuenta = document.getElementById("btnEliminarCuenta");


    // ==========================================
    // BOTONES DE EXPORTACIÓN
    // ==========================================

    const btnExportarCuentas = document.getElementById(
        "btnExportarCuentas"
    );

    const btnExportarMovimientos = document.getElementById(
        "btnExportarMovimientos"
    );

    const btnExportarCuentasExcel = document.getElementById(
        "btnExportarCuentasExcel"
    );

    const btnExportarMovimientosExcel = document.getElementById(
        "btnExportarMovimientosExcel"
    );

    const btnExportarCuentasBinario = document.getElementById(
        "btnExportarCuentasBinario"
    );


    // ==========================================
    // REQ03 - ELEMENTOS DEL REPORTE FILTRADO
    // ==========================================

    const formReporteMovimientos = document.getElementById(
        "formReporteMovimientos"
    );

    const reporteNumeroCuenta = document.getElementById(
        "reporteNumeroCuenta"
    );

    const reporteFechaDesde = document.getElementById(
        "reporteFechaDesde"
    );

    const reporteFechaHasta = document.getElementById(
        "reporteFechaHasta"
    );

    const btnExportarMovimientosFiltrados = document.getElementById(
        "btnExportarMovimientosFiltrados"
    );


    // ==========================================
    // FORMATO DE MONEDA CHILENA
    // ==========================================

    function formatoMoneda(valor) {

        return new Intl.NumberFormat("es-CL", {
            style: "currency",
            currency: "CLP",
            maximumFractionDigits: 0
        }).format(Number(valor) || 0);

    }


    // ==========================================
    // FORMATO DE FECHAS
    // ==========================================

    function formatoFecha(fecha) {

        if (!fecha) {

            return "Sin fecha";

        }

        const partes = String(fecha).split("-");

        if (partes.length !== 3) {

            return fecha;

        }

        const [anio, mes, dia] = partes;

        return `${dia}/${mes}/${anio}`;

    }


    // ==========================================
    // OBTENER FECHA LOCAL
    // ==========================================

    function obtenerFechaLocal(fecha = new Date()) {

        const anio = fecha.getFullYear();

        const mes = String(
            fecha.getMonth() + 1
        ).padStart(2, "0");

        const dia = String(
            fecha.getDate()
        ).padStart(2, "0");

        return `${anio}-${mes}-${dia}`;

    }


    // ==========================================
    // ALERTAS SWEETALERT2
    // ==========================================

    function mostrarError(mensaje) {

        return Swal.fire({
            icon: "error",
            title: "Error",
            text: mensaje,
            confirmButtonColor: "#dc3545"
        });

    }


    function mostrarExito(mensaje) {

        return Swal.fire({
            icon: "success",
            title: "Operación exitosa",
            text: mensaje,
            confirmButtonColor: "#198754",
            timer: 1800,
            showConfirmButton: false
        });

    }


    function mostrarAdvertencia(mensaje) {

        return Swal.fire({
            icon: "warning",
            title: "Atención",
            text: mensaje,
            confirmButtonColor: "#0d6efd"
        });

    }


    // ==========================================
    // COMUNICACIÓN CON LA API DE FLASK
    // ==========================================

    async function solicitarAPI(url, opciones = {}) {

        const respuesta = await fetch(url, opciones);

        const datos = await respuesta.json();

        if (!respuesta.ok) {

            throw new Error(
                datos.error || "No se pudo completar la operación."
            );

        }

        return datos;

    }


    // ==========================================
    // CREAR CELDAS DE TABLA
    // ==========================================

    function crearCelda(valor) {

        const celda = document.createElement("td");

        // textContent evita interpretar los datos como HTML.

        celda.textContent = valor ?? "";

        return celda;

    }


    // ==========================================
    // MOSTRAR TABLAS VACÍAS
    // ==========================================

    function mostrarTablaVacia(tabla, columnas, mensaje) {

        if (!tabla) return;

        tabla.replaceChildren();

        const fila = document.createElement("tr");

        const celda = document.createElement("td");

        celda.colSpan = columnas;

        celda.className = "text-center text-secondary py-4";

        celda.textContent = mensaje;

        fila.appendChild(celda);

        tabla.appendChild(fila);

    }


    // ==========================================
    // CARGAR CUENTAS CORRIENTES
    // ==========================================

    async function cargarCuentas() {

        cuentasRegistradas = await solicitarAPI("/api/cuentas");

        renderizarCuentas();

        cargarSelectoresCuentas();

        actualizarEstadisticas();

    }


    // ==========================================
    // MOSTRAR CUENTAS EN LA TABLA
    // ==========================================

    function renderizarCuentas() {

        if (!tablaCuentas) return;

        tablaCuentas.replaceChildren();

        cuentaSeleccionada = null;

        actualizarBotonesCuenta();

        if (cuentasRegistradas.length === 0) {

            mostrarTablaVacia(
                tablaCuentas,
                3,
                "No hay cuentas registradas."
            );

            return;

        }

        cuentasRegistradas.forEach(cuenta => {

            const fila = document.createElement("tr");

            fila.style.cursor = "pointer";

            fila.tabIndex = 0;

            fila.appendChild(
                crearCelda(cuenta.numero)
            );

            fila.appendChild(
                crearCelda(cuenta.titular)
            );

            fila.appendChild(
                crearCelda(formatoMoneda(cuenta.saldo))
            );


            // Seleccionar una cuenta al pulsar la fila.

            fila.addEventListener("click", () => {

                seleccionarCuenta(cuenta, fila);

            });


            // Permitir selección mediante teclado.

            fila.addEventListener("keydown", evento => {

                if (evento.key === "Enter" || evento.key === " ") {

                    evento.preventDefault();

                    seleccionarCuenta(cuenta, fila);

                }

            });

            tablaCuentas.appendChild(fila);

        });

    }


    // ==========================================
    // SELECCIONAR CUENTA CORRIENTE
    // ==========================================

    function seleccionarCuenta(cuenta, fila) {

        tablaCuentas.querySelectorAll("tr").forEach(elemento => {

            elemento.classList.remove("table-primary");

        });

        fila.classList.add("table-primary");

        cuentaSeleccionada = cuenta;

        actualizarBotonesCuenta();

    }


    // ==========================================
    // HABILITAR BOTONES DE EDICIÓN Y ELIMINACIÓN
    // ==========================================

    function actualizarBotonesCuenta() {

        if (btnEditarCuenta) {

            btnEditarCuenta.disabled = !cuentaSeleccionada;

        }

        if (btnEliminarCuenta) {

            btnEliminarCuenta.disabled = !cuentaSeleccionada;

        }

    }


    // ==========================================
    // CARGAR SELECTORES DE CUENTAS
    // ==========================================

    function llenarSelectorCuentas(selector) {

        if (!selector) return;

        const valorAnterior = selector.value;

        selector.replaceChildren();

        const opcionInicial = document.createElement("option");

        opcionInicial.value = "";

        opcionInicial.textContent = "Seleccione una cuenta";

        selector.appendChild(opcionInicial);


        // Agregar todas las cuentas registradas.

        cuentasRegistradas.forEach(cuenta => {

            const opcion = document.createElement("option");

            opcion.value = cuenta.numero;

            opcion.textContent = `${cuenta.numero} - ${cuenta.titular}`;

            selector.appendChild(opcion);

        });


        // Conservar la selección anterior si todavía existe.

        const existe = cuentasRegistradas.some(cuenta => {

            return String(cuenta.numero) === valorAnterior;

        });

        if (existe) {

            selector.value = valorAnterior;

        }

    }


    function cargarSelectoresCuentas() {

        // Selector para registrar abonos y cargos.

        llenarSelectorCuentas(movNumeroCuenta);

        // REQ03: selector para exportar movimientos filtrados.

        llenarSelectorCuentas(reporteNumeroCuenta);

    }


    // ==========================================
    // CREAR CUENTA CORRIENTE
    // ==========================================

    if (formCrearCuenta) {

        formCrearCuenta.addEventListener("submit", async evento => {

            evento.preventDefault();

            const numero = Number(
                document.getElementById("cuentaNumero").value
            );

            const rut = document.getElementById(
                "cuentaRut"
            ).value.trim();

            const titular = document.getElementById(
                "cuentaTitular"
            ).value.trim();

            const saldo = Number(
                document.getElementById("cuentaSaldo").value
            );


            // Validar los datos ingresados.

            if (!Number.isSafeInteger(numero) || numero <= 0) {

                return mostrarAdvertencia(
                    "Ingrese un número de cuenta válido."
                );

            }

            if (!rut || !titular) {

                return mostrarAdvertencia(
                    "Complete todos los campos obligatorios."
                );

            }

            if (!Number.isFinite(saldo) || saldo < 0) {

                return mostrarAdvertencia(
                    "Ingrese un saldo inicial válido."
                );

            }


            try {

                const respuesta = await solicitarAPI("/api/cuentas", {

                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify({
                        numero,
                        rut,
                        titular,
                        saldo
                    })

                });


                // Cerrar el modal de Bootstrap.

                const modalElemento = document.getElementById(
                    "modalCrearCuenta"
                );

                if (modalElemento) {

                    const modal = bootstrap.Modal.getInstance(
                        modalElemento
                    );

                    if (modal) {

                        modal.hide();

                    }

                }


                // Limpiar formulario y actualizar información.

                formCrearCuenta.reset();

                await cargarCuentas();

                mostrarExito(
                    respuesta.mensaje || "Cuenta creada correctamente."
                );

            } catch (error) {

                mostrarError(error.message);

            }

        });

    }


    // ==========================================
    // EDITAR CUENTA CORRIENTE
    // ==========================================

    if (btnEditarCuenta) {

        btnEditarCuenta.addEventListener("click", async () => {

            if (!cuentaSeleccionada) {

                return mostrarAdvertencia(
                    "Seleccione una cuenta corriente."
                );

            }

            const cuenta = cuentaSeleccionada;

            const resultado = await Swal.fire({

                title: "Editar cuenta corriente",

                html: `
                    <label for="editarRut" class="form-label">
                        RUT del titular
                    </label>

                    <input
                        id="editarRut"
                        class="swal2-input"
                        maxlength="12"
                    >

                    <label for="editarTitular" class="form-label mt-3">
                        Nombre del titular
                    </label>

                    <input
                        id="editarTitular"
                        class="swal2-input"
                        maxlength="105"
                    >
                `,

                didOpen: () => {

                    document.getElementById("editarRut").value =
                        cuenta.rut;

                    document.getElementById("editarTitular").value =
                        cuenta.titular;

                },

                showCancelButton: true,

                confirmButtonText: "Guardar cambios",

                cancelButtonText: "Cancelar",

                confirmButtonColor: "#0d6efd",

                focusConfirm: false,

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


            if (!resultado.isConfirmed) return;


            try {

                const respuesta = await solicitarAPI(
                    `/api/cuentas/${cuenta.numero}`, {
                        method: "PUT",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify(resultado.value)
                    }
                );

                await cargarCuentas();

                mostrarExito(
                    respuesta.mensaje || "Cuenta actualizada."
                );

            } catch (error) {

                mostrarError(error.message);

            }

        });

    }


    // ==========================================
    // ELIMINAR CUENTA CORRIENTE
    // ==========================================

    if (btnEliminarCuenta) {

        btnEliminarCuenta.addEventListener("click", async () => {

            if (!cuentaSeleccionada) {

                return mostrarAdvertencia(
                    "Seleccione una cuenta corriente."
                );

            }

            const cuenta = cuentaSeleccionada;

            const resultado = await Swal.fire({

                icon: "warning",

                title: "¿Eliminar cuenta?",

                text: `Se eliminará la cuenta ${cuenta.numero}.`,

                showCancelButton: true,

                confirmButtonText: "Sí, eliminar",

                cancelButtonText: "Cancelar",

                confirmButtonColor: "#dc3545"

            });

            if (!resultado.isConfirmed) return;


            try {

                const respuesta = await solicitarAPI(
                    `/api/cuentas/${cuenta.numero}`, {
                        method: "DELETE"
                    }
                );

                await cargarCuentas();

                await cargarMovimientos();

                mostrarExito(
                    respuesta.mensaje || "Cuenta eliminada."
                );

            } catch (error) {

                mostrarError(error.message);

            }

        });

    }


    // ==========================================
    // CARGAR MOVIMIENTOS
    // ==========================================

    async function cargarMovimientos() {

        movimientosRegistrados = await solicitarAPI(
            "/api/movimientos"
        );

        renderizarMovimientos();

        actualizarEstadisticas();

    }


    // ==========================================
    // MOSTRAR HISTORIAL DE MOVIMIENTOS
    // ==========================================

    function renderizarMovimientos() {

        if (!tablaMovimientos) return;

        tablaMovimientos.replaceChildren();

        if (movimientosRegistrados.length === 0) {

            mostrarTablaVacia(
                tablaMovimientos,
                5,
                "No existen movimientos registrados."
            );

            return;

        }


        movimientosRegistrados.forEach(movimiento => {

            const fila = document.createElement("tr");

            const esAbono = movimiento.tipo === "Abono";

            fila.appendChild(
                crearCelda(movimiento.id)
            );

            fila.appendChild(
                crearCelda(movimiento.numero)
            );


            // Mostrar distintivo según el tipo de movimiento.

            const celdaTipo = document.createElement("td");

            const distintivo = document.createElement("span");

            distintivo.className = esAbono ?
                "badge bg-success" :
                "badge bg-danger";

            distintivo.textContent = movimiento.tipo;

            celdaTipo.appendChild(distintivo);

            fila.appendChild(celdaTipo);


            // Mostrar monto.

            const celdaMonto = crearCelda(
                formatoMoneda(movimiento.monto)
            );

            celdaMonto.className = esAbono ?
                "text-success fw-semibold" :
                "text-danger fw-semibold";

            fila.appendChild(celdaMonto);


            // REQ02: mostrar fecha del movimiento.

            fila.appendChild(
                crearCelda(formatoFecha(movimiento.fecha))
            );

            tablaMovimientos.appendChild(fila);

        });

    }


    // ==========================================
    // REGISTRAR ABONOS Y CARGOS
    // ==========================================

    if (formMovimiento) {

        formMovimiento.addEventListener("submit", async evento => {

            evento.preventDefault();

            const numero = Number(movNumeroCuenta.value);

            const tipoSeleccionado = document.querySelector(
                'input[name="tipo"]:checked'
            );

            const tipo = tipoSeleccionado?.value;

            const monto = Number(
                document.getElementById("movMonto").value
            );


            // Validar número de cuenta.

            if (!Number.isSafeInteger(numero) || numero <= 0) {

                return mostrarAdvertencia(
                    "Seleccione una cuenta corriente."
                );

            }


            // Validar tipo de movimiento.

            if (!["abono", "cargo"].includes(tipo)) {

                return mostrarAdvertencia(
                    "Seleccione un tipo de movimiento."
                );

            }


            // Validar monto.

            if (!Number.isFinite(monto) || monto <= 0) {

                return mostrarAdvertencia(
                    "El monto debe ser mayor que cero."
                );

            }


            // Confirmar la operación.

            const resultado = await Swal.fire({

                icon: "question",

                title: "Confirmar movimiento",

                text: `¿Desea registrar un ${tipo} de ${formatoMoneda(monto)} en la cuenta ${numero}?`,

                showCancelButton: true,

                confirmButtonText: "Confirmar",

                cancelButtonText: "Cancelar",

                confirmButtonColor: "#0d6efd"

            });

            if (!resultado.isConfirmed) return;


            try {

                const respuesta = await solicitarAPI(
                    "/api/movimientos", {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json"
                        },

                        body: JSON.stringify({
                            numero,
                            tipo,
                            monto
                        })
                    }
                );


                // Limpiar formulario.

                formMovimiento.reset();


                // Actualizar cuentas y movimientos.

                await Promise.all([
                    cargarCuentas(),
                    cargarMovimientos()
                ]);

                mostrarExito(
                    respuesta.mensaje || "Movimiento registrado."
                );

            } catch (error) {

                mostrarError(error.message);

            }

        });

    }


    // ==========================================
    // ACTUALIZAR TARJETAS DE ESTADÍSTICAS
    // ==========================================

    function actualizarEstadisticas() {

        const abonos = movimientosRegistrados
            .filter(movimiento => movimiento.tipo === "Abono")
            .reduce((total, movimiento) => {

                return total + Number(movimiento.monto);

            }, 0);


        const cargos = movimientosRegistrados
            .filter(movimiento => movimiento.tipo === "Cargo")
            .reduce((total, movimiento) => {

                return total + Number(movimiento.monto);

            }, 0);


        if (totalCuentas) {

            totalCuentas.textContent = cuentasRegistradas.length;

        }

        if (totalAbonos) {

            totalAbonos.textContent = formatoMoneda(abonos);

        }

        if (totalCargos) {

            totalCargos.textContent = formatoMoneda(cargos);

        }

    }


    // ==========================================
    // DESCARGAR ARCHIVOS DESDE FLASK
    // ==========================================

    async function descargarArchivo(url, nombreArchivo) {

        const respuesta = await fetch(url);


        // Verificar si Flask devolvió un error.

        if (!respuesta.ok) {

            let mensaje = "No se pudo generar el reporte.";

            try {

                const datos = await respuesta.json();

                mensaje = datos.error || mensaje;

            } catch {

                // Mantener el mensaje general.

            }

            throw new Error(mensaje);

        }


        // Convertir la respuesta en un archivo descargable.

        const archivo = await respuesta.blob();

        const urlTemporal = URL.createObjectURL(archivo);

        const enlace = document.createElement("a");

        enlace.href = urlTemporal;

        enlace.download = nombreArchivo;

        document.body.appendChild(enlace);

        enlace.click();

        enlace.remove();


        // Liberar la memoria utilizada.

        setTimeout(() => {

            URL.revokeObjectURL(urlTemporal);

        }, 1000);

    }


    // ==========================================
    // CONFIRMAR Y DESCARGAR REPORTES
    // ==========================================

    async function confirmarDescarga(
        url,
        nombreArchivo,
        titulo,
        mensaje
    ) {

        const resultado = await Swal.fire({

            icon: "question",

            title: titulo,

            text: mensaje,

            showCancelButton: true,

            confirmButtonText: "Descargar",

            cancelButtonText: "Cancelar",

            confirmButtonColor: "#198754"

        });

        if (!resultado.isConfirmed) return;


        try {

            Swal.fire({

                title: "Generando reporte",

                text: "Espere un momento...",

                allowOutsideClick: false,

                allowEscapeKey: false,

                didOpen: () => {

                    Swal.showLoading();

                }

            });


            await descargarArchivo(url, nombreArchivo);

            mostrarExito(
                "El reporte se generó correctamente."
            );

        } catch (error) {

            mostrarError(error.message);

        }

    }


    // ==========================================
    // EXPORTAR CUENTAS CSV
    // ==========================================

    if (btnExportarCuentas) {

        btnExportarCuentas.addEventListener("click", () => {

            confirmarDescarga(

                "/exportar/cuentas",

                "reporte_cuentas.csv",

                "Exportar cuentas",

                "Se generará un reporte de cuentas en formato CSV."

            );

        });

    }


    // ==========================================
    // EXPORTAR MOVIMIENTOS CSV
    // ==========================================

    if (btnExportarMovimientos) {

        btnExportarMovimientos.addEventListener("click", () => {

            confirmarDescarga(

                "/exportar/movimientos",

                "reporte_movimientos.csv",

                "Exportar movimientos",

                "Se generará un reporte de movimientos en formato CSV."

            );

        });

    }


    // ==========================================
    // EXPORTAR CUENTAS EXCEL
    // ==========================================

    if (btnExportarCuentasExcel) {

        btnExportarCuentasExcel.addEventListener("click", () => {

            confirmarDescarga(

                "/exportar/cuentas/excel",

                "reporte_cuentas.xlsx",

                "Exportar cuentas Excel",

                "Se descargarán las cuentas corrientes en formato Excel."

            );

        });

    }


    // ==========================================
    // EXPORTAR TODOS LOS MOVIMIENTOS EXCEL
    // ==========================================

    if (btnExportarMovimientosExcel) {

        btnExportarMovimientosExcel.addEventListener("click", () => {

            confirmarDescarga(

                "/exportar/movimientos/excel",

                "reporte_movimientos.xlsx",

                "Exportar movimientos Excel",

                "Se descargarán todos los movimientos registrados."

            );

        });

    }


    // ==========================================
    // REQ03 - CONFIGURAR FECHAS PREDETERMINADAS
    // ==========================================

    function configurarFechasReporte() {

        if (!reporteFechaDesde || !reporteFechaHasta) return;

        const hoy = new Date();

        const primerDiaMes = new Date(
            hoy.getFullYear(),
            hoy.getMonth(),
            1
        );


        // Fecha inicial: primer día del mes actual.

        reporteFechaDesde.value = obtenerFechaLocal(
            primerDiaMes
        );


        // Fecha final: día actual.

        reporteFechaHasta.value = obtenerFechaLocal(hoy);


        // Evitar seleccionar fechas futuras.

        reporteFechaDesde.max = obtenerFechaLocal(hoy);

        reporteFechaHasta.max = obtenerFechaLocal(hoy);

        reporteFechaHasta.min = reporteFechaDesde.value;

    }


    // ==========================================
    // REQ03 - VALIDAR RANGO DE FECHAS
    // ==========================================

    if (reporteFechaDesde && reporteFechaHasta) {

        reporteFechaDesde.addEventListener("change", () => {

            reporteFechaHasta.min = reporteFechaDesde.value;

            if (
                reporteFechaHasta.value &&
                reporteFechaDesde.value > reporteFechaHasta.value
            ) {

                reporteFechaHasta.value = reporteFechaDesde.value;

            }

        });

    }


    // ==========================================
    // REQ03 - EXPORTAR MOVIMIENTOS FILTRADOS
    // ==========================================

    if (
        formReporteMovimientos &&
        reporteNumeroCuenta &&
        reporteFechaDesde &&
        reporteFechaHasta
    ) {

        formReporteMovimientos.addEventListener(
            "submit",
            async evento => {

                evento.preventDefault();


                // Obtener los tres parámetros del reporte.

                const numero = reporteNumeroCuenta.value;

                const fechaDesde = reporteFechaDesde.value;

                const fechaHasta = reporteFechaHasta.value;


                // Validar cuenta corriente.

                if (!numero) {

                    return mostrarAdvertencia(
                        "Seleccione una cuenta corriente."
                    );

                }


                // Validar fechas obligatorias.

                if (!fechaDesde || !fechaHasta) {

                    return mostrarAdvertencia(
                        "Seleccione la fecha inicial y la fecha final."
                    );

                }


                // Validar orden cronológico.

                if (fechaDesde > fechaHasta) {

                    return mostrarAdvertencia(
                        "La fecha desde no puede ser mayor que la fecha hasta."
                    );

                }


                // Validar fechas futuras.

                const hoy = obtenerFechaLocal();

                if (fechaDesde > hoy || fechaHasta > hoy) {

                    return mostrarAdvertencia(
                        "No puede seleccionar fechas futuras."
                    );

                }


                // Construir los parámetros enviados a Flask.

                const parametros = new URLSearchParams({

                    numero: numero,

                    fecha_desde: fechaDesde,

                    fecha_hasta: fechaHasta

                });


                // Construir la ruta del reporte filtrado.

                const url =
                    `/exportar/movimientos/filtrado?${parametros.toString()}`;


                // Construir nombre del archivo Excel.

                const nombreArchivo =
                    `movimientos_cuenta_${numero}_${fechaDesde}_${fechaHasta}.xlsx`;


                // Deshabilitar temporalmente el botón.

                if (btnExportarMovimientosFiltrados) {

                    btnExportarMovimientosFiltrados.disabled = true;

                }


                try {

                    await confirmarDescarga(

                        url,

                        nombreArchivo,

                        "Exportar movimientos filtrados",

                        `Cuenta: ${numero}. Desde ${formatoFecha(fechaDesde)} hasta ${formatoFecha(fechaHasta)}.`

                    );

                } finally {

                    if (btnExportarMovimientosFiltrados) {

                        btnExportarMovimientosFiltrados.disabled = false;

                    }

                }

            }
        );

    }


    // ==========================================
    // REQ04 - EXPORTAR CUENTAS EN ARCHIVO BINARIO
    // ==========================================

    if (btnExportarCuentasBinario) {

        btnExportarCuentasBinario.addEventListener("click", () => {

            confirmarDescarga(

                "/exportar/cuentas/binario",

                "reporte_cuentas.dat",

                "Exportar reporte binario",

                "Se descargarán todas las cuentas corrientes sin incluir el campo Clave."

            );

        });

    }


    // ==========================================
    // MENÚ LATERAL
    // ==========================================

    const btnMenu = document.getElementById("btnMenu");

    const sidebar = document.getElementById("sidebar");

    if (btnMenu && sidebar) {

        btnMenu.addEventListener("click", () => {

            sidebar.classList.toggle("active");

        });

    }


    // ==========================================
    // BOTÓN DE AYUDA
    // ==========================================

    const btnAyuda = document.getElementById("btnAyuda");

    if (btnAyuda) {

        btnAyuda.addEventListener("click", () => {

            Swal.fire({

                icon: "info",

                title: "Sistema de Cuentas Corrientes",

                text: "Administre cuentas, registre abonos y cargos, y genere reportes CSV, Excel y binarios.",

                confirmButtonText: "Entendido"

            });

        });

    }


    // ==========================================
    // BOTÓN SALIR
    // ==========================================

    const btnSalir = document.getElementById("btnSalir");

    if (btnSalir) {

        btnSalir.addEventListener("click", async evento => {

            evento.preventDefault();

            const resultado = await Swal.fire({

                icon: "question",

                title: "¿Desea salir?",

                text: "Regresará a la página principal.",

                showCancelButton: true,

                confirmButtonText: "Aceptar",

                cancelButtonText: "Cancelar"

            });

            if (resultado.isConfirmed) {

                window.location.href = "/";

            }

        });

    }


    // ==========================================
    // INICIAR SISTEMA
    // ==========================================

    async function iniciarSistema() {

        try {

            // Configurar fechas del reporte filtrado.

            configurarFechasReporte();


            // Cargar información desde Flask.

            await Promise.all([

                cargarCuentas(),

                cargarMovimientos()

            ]);

            console.log(
                "Sistema de Cuentas Corrientes iniciado correctamente."
            );

            console.log(
                "REQ03: Reportes filtrados habilitados."
            );

            console.log(
                "REQ04: Reportes binarios habilitados."
            );

        } catch (error) {

            console.error(error);

            mostrarError(
                "No se pudo cargar la información del sistema."
            );

        }

    }


    // Ejecutar inicialización.

    iniciarSistema();

});