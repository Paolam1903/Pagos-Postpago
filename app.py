import streamlit as st
import pandas as pd
from sqlalchemy import text
from conexion import obtener_conexion

# ==========================================
# CONFIGURACIÓN GENERAL
# ==========================================

st.set_page_config(
    page_title="Dashboard Postpago",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Dashboard de Ventas y Pagos Postpago")
st.caption("SER Comunicaciones | PostgreSQL 18")


# ==========================================
# CONSULTAR VENTAS
# ==========================================

@st.cache_data(ttl=300)
def cargar_ventas():
    motor = obtener_conexion()

    consulta = text("""
        SELECT
            id,
            numero_linea,
            fecha_factura,
            "Documento" AS documento,
            "Sucursal" AS sucursal,
            "NombreVendedor" AS vendedor,
            "RolVendedor" AS rol,
            "Plan" AS plan,
            "ProductoDeVenta" AS producto,
            cfm_con_iva AS cargo_basico,
            puntos
        FROM public.tbl_facturas
    """)

    with motor.connect() as conexion:
        datos = pd.read_sql(consulta, conexion)

    return datos


# ==========================================
# CONSULTAR ESTADOS DE PAGOS
# ==========================================

@st.cache_data(ttl=300)
def cargar_estados_pagos():
    motor = obtener_conexion()

    consulta = text("""
        SELECT
            numero_linea,
            corte_1,
            corte_2,
            corte_3,
            corte_6,
            total_neto,
            estado_pago
        FROM public.v_estado_pagos_min
    """)

    with motor.connect() as conexion:
        datos = pd.read_sql(consulta, conexion)

    return datos

@st.cache_data(ttl=300)
def cargar_conciliacion():
    motor = obtener_conexion()

    consulta = text("""
        SELECT *
        FROM public.v_conciliacion_por_venta
    """)

    with motor.connect() as conexion:
        return pd.read_sql(consulta, conexion)
    
# ==========================================
# DASHBOARD PRINCIPAL
# ==========================================

try:
    ventas = cargar_ventas()
    pagos = cargar_estados_pagos()
    conciliacion = cargar_conciliacion()

    # --------------------------------------
    # FILTROS
    # --------------------------------------

    st.sidebar.header("Filtros")

    meses = sorted(
        ventas["fecha_factura"].dropna().unique()
    )

    mes = st.sidebar.multiselect(
        "Mes de facturación",
        meses,
        default=meses
    )

    sucursales = sorted(
        ventas["sucursal"].dropna().unique()
    )

    sucursal = st.sidebar.multiselect(
        "Sucursal",
        sucursales,
        default=sucursales
    )

    filtrado = ventas[
        ventas["fecha_factura"].isin(mes)
        & ventas["sucursal"].isin(sucursal)
    ].copy()

    # ======================================
    # SECCIÓN 1: VENTAS
    # ======================================

    st.header("📊 Resumen de ventas")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total de ventas",
        f"{len(filtrado):,}"
    )

    col2.metric(
        "Cargo básico total",
        f"${filtrado['cargo_basico'].sum():,.0f}"
    )

    col3.metric(
        "Puntos acumulados",
        f"{filtrado['puntos'].sum():,.2f}"
    )

    # --------------------------------------
    # VENTAS POR MES
    # --------------------------------------

    st.subheader("Ventas por mes")

    resumen = (
        filtrado.groupby(
            "fecha_factura",
            as_index=False
        )
        .agg(
            ventas=("id", "count")
        )
    )

    orden_meses = [
        "Enero_2026",
        "Febrero_2026",
        "Marzo_2026",
        "Abril_2026",
        "Mayo_2026",
        "Junio_2026",
        "Julio_2026",
        "Agosto_2026",
        "Septiembre_2026",
        "Octubre_2026",
        "Noviembre_2026",
        "Diciembre_2026"
    ]

    resumen["fecha_factura"] = pd.Categorical(
        resumen["fecha_factura"],
        categories=orden_meses,
        ordered=True
    )

    resumen = resumen.sort_values(
        "fecha_factura"
    )

    st.bar_chart(
        resumen,
        x="fecha_factura",
        y="ventas"
    )

    # --------------------------------------
    # VENTAS POR SUCURSAL
    # --------------------------------------

    st.subheader("Ventas por sucursal")

    sucursales_resumen = (
        filtrado.groupby(
            "sucursal",
            as_index=False
        )
        .agg(
            ventas=("id", "count")
        )
        .sort_values(
            "ventas",
            ascending=False
        )
    )

    st.bar_chart(
        sucursales_resumen,
        x="sucursal",
        y="ventas"
    )

    # --------------------------------------
    # DETALLE DE VENTAS
    # --------------------------------------

    st.subheader("Detalle de ventas")

    st.dataframe(
        filtrado,
        width="stretch",
        hide_index=True
    )

    # ======================================
    # SECCIÓN 2: PAGOS
    # ======================================

    st.divider()

    st.header("💰 Seguimiento de pagos Postpago")

    st.warning(
        "Los estados de pago son provisionales y se calculan "
        "por MIN sobre el histórico. Todavía no representan "
        "comisiones definitivas asociadas a cada venta."
    )

    # --------------------------------------
    # RESUMEN DE ESTADOS
    # --------------------------------------

    estados = (
        pagos.groupby("estado_pago")
        .size()
        .reset_index(
            name="cantidad_lineas"
        )
    )

    st.subheader("Resumen de estados de pago")

    st.dataframe(
        estados,
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------------
    # INDICADORES DE PAGOS
    # --------------------------------------

    sin_pago = len(
        pagos[
            pagos["estado_pago"]
            == "SIN_PAGO_NETO_POSITIVO"
        ]
    )

    solo_corte_1 = len(
        pagos[
            pagos["estado_pago"]
            == "SOLO_CORTE_1"
        ]
    )

    todos_cortes = len(
        pagos[
            pagos["estado_pago"]
            == "TODOS_LOS_CORTES"
        ]
    )

    pagos_parciales = len(
        pagos[
            pagos["estado_pago"]
            == "PAGOS_PARCIALES"
        ]
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Sin pago neto positivo",
        f"{sin_pago:,}"
    )

    col2.metric(
        "Solo corte 1",
        f"{solo_corte_1:,}"
    )

    col3.metric(
        "Todos los cortes",
        f"{todos_cortes:,}"
    )

    col4.metric(
        "Pagos parciales",
        f"{pagos_parciales:,}"
    )

    # --------------------------------------
    # CONSULTAR LINEAS POR ESTADO
    # --------------------------------------

    st.subheader("Consultar líneas por estado")

    estado_seleccionado = st.selectbox(
        "Selecciona un estado de pago",
        sorted(
            pagos["estado_pago"]
            .dropna()
            .unique()
        )
    )

    detalle = pagos[
        pagos["estado_pago"]
        == estado_seleccionado
    ].copy()

    st.metric(
        "Líneas encontradas",
        f"{len(detalle):,}"
    )

    st.dataframe(
        detalle,
        use_container_width=True,
        hide_index=True
    )

    # --------------------------------------
    # BUSCAR MIN
    # --------------------------------------

    st.subheader("🔎 Buscar número de línea")

    min_busqueda = st.text_input(
        "Escribe el número de línea (MIN)"
    )

    if min_busqueda.strip():
        resultado_min = pagos[
            pagos["numero_linea"].astype(str)
            == min_busqueda.strip()
        ]

        if not resultado_min.empty:
            st.dataframe(
                resultado_min,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info(
                "No se encontraron pagos para este MIN "
                "en la vista de seguimiento."
            )


    # ======================================
    # CONCILIACIÓN DE VENTAS Y PAGOS
    # ======================================

    st.divider()
    st.header("🔎 Conciliación de ventas y pagos")

    st.info(
        "Clasificación preliminar por MIN. "
        "Los pagos todavía no están asociados "
        "de forma definitiva a cada factura."
    )

    conciliacion_filtrada = conciliacion[
        conciliacion["fecha_factura"].isin(mes)
        & conciliacion["sucursal"].isin(sucursal)
    ].copy()

    estados_conciliacion = (
        conciliacion_filtrada.groupby("estado_conciliacion")
        .size()
        .reset_index(name="cantidad_ventas")
    )

    st.subheader("Resumen de conciliación")

    st.dataframe(
        estados_conciliacion,
        width="stretch",
        hide_index=True
    )

    estado_conciliacion_seleccionado = st.selectbox(
        "Selecciona un estado de conciliación",
        sorted(
            conciliacion_filtrada["estado_conciliacion"]
            .dropna()
            .unique()
        )
    )

    detalle_conciliacion = conciliacion_filtrada[
        conciliacion_filtrada["estado_conciliacion"]
        == estado_conciliacion_seleccionado
    ]

    st.metric(
        "Ventas encontradas",
        f"{len(detalle_conciliacion):,}"
    )

    st.dataframe(
        detalle_conciliacion,
        width="stretch",
        hide_index=True
    )

    # ======================================
    # SECCIÓN 3: DESCARGAR RESULTADOS
    # ======================================

    st.divider()

    st.header("📥 Descargar información")

    st.caption(
        "Descarga los resultados en formato CSV, "
        "compatible con Excel."
    )

    # --------------------------------------
    # DESCARGAR VENTAS FILTRADAS
    # --------------------------------------

    csv_ventas = filtrado.to_csv(
        index=False,
        sep=";"
    ).encode("utf-8-sig")

    st.download_button(
        label="📊 Descargar ventas filtradas",
        data=csv_ventas,
        file_name="ventas_postpago.csv",
        mime="text/csv",
        width="stretch"
    )

    # --------------------------------------
    # DESCARGAR LINEAS POR ESTADO DE PAGO
    # --------------------------------------

    csv_pagos = detalle.to_csv(
        index=False,
        sep=";"
    ).encode("utf-8-sig")

    st.download_button(
        label="💰 Descargar líneas por estado de pago",
        data=csv_pagos,
        file_name="estados_pagos_postpago.csv",
        mime="text/csv",
        width="stretch"
    )

    # --------------------------------------
    # DESCARGAR CONCILIACION SELECCIONADA
    # --------------------------------------

    csv_conciliacion = detalle_conciliacion.to_csv(
        index=False,
        sep=";"
    ).encode("utf-8-sig")

    st.download_button(
        label="🔎 Descargar conciliación seleccionada",
        data=csv_conciliacion,
        file_name="conciliacion_seleccionada.csv",
        mime="text/csv",
        width="stretch"
    )

    # --------------------------------------
    # DESCARGAR TODAS LAS CONCILIACIONES
    # SEGUN LOS FILTROS APLICADOS
    # --------------------------------------

    csv_todas_conciliaciones = conciliacion_filtrada.to_csv(
        index=False,
        sep=";"
    ).encode("utf-8-sig")

    st.download_button(
        label="📋 Descargar todas las conciliaciones filtradas",
        data=csv_todas_conciliaciones,
        file_name="conciliaciones_postpago.csv",
        mime="text/csv",
        width="stretch"
    )

except Exception as error:
    st.error(
        "No fue posible cargar la información desde PostgreSQL."
    )
    st.exception(error)