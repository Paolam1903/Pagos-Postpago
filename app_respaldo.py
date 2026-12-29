import streamlit as st
import pandas as pd
from sqlalchemy import text
from conexion import obtener_conexion

st.set_page_config(
    page_title="Dashboard Postpago",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Dashboard de Ventas Postpago")
st.caption("SER Comunicaciones | PostgreSQL 18")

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
        return pd.read_sql(consulta, conexion)

try:
    ventas = cargar_ventas()

    st.sidebar.header("Filtros")

    meses = sorted(ventas["fecha_factura"].dropna().unique())
    mes = st.sidebar.multiselect(
        "Mes de facturación",
        meses,
        default=meses
    )

    sucursales = sorted(ventas["sucursal"].dropna().unique())
    sucursal = st.sidebar.multiselect(
        "Sucursal",
        sucursales,
        default=sucursales
    )

    filtrado = ventas[
        ventas["fecha_factura"].isin(mes)
        & ventas["sucursal"].isin(sucursal)
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric("Ventas", f"{len(filtrado):,}")
    col2.metric(
        "Cargo básico total",
        f"${filtrado['cargo_basico'].sum():,.0f}"
    )
    col3.metric(
        "Puntos",
        f"{filtrado['puntos'].sum():,.2f}"
    )

    st.subheader("Ventas por mes")

    resumen = (
        filtrado.groupby("fecha_factura", as_index=False)
        .agg(ventas=("id", "count"))
    )

    st.bar_chart(
        resumen,
        x="fecha_factura",
        y="ventas"
    )

    st.subheader("Ventas por sucursal")

    sucursales_resumen = (
        filtrado.groupby("sucursal", as_index=False)
        .agg(ventas=("id", "count"))
        .sort_values("ventas", ascending=False)
    )

    st.bar_chart(
        sucursales_resumen,
        x="sucursal",
        y="ventas"
    )

    st.subheader("Detalle de ventas")

    st.dataframe(
        filtrado,
        use_container_width=True,
        hide_index=True
    )

except Exception as error:
    st.error("No fue posible consultar PostgreSQL.")
    st.exception(error)