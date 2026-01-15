import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta
import os

# --- CORRECCIÓN AQUÍ: layout="centered" es la forma correcta ---
st.set_page_config(page_title="Mi Control Financiero", layout="centered")

# --- NOMBRES DE ARCHIVOS (BASE DE DATOS) ---
FILE_MOV = "movimientos.csv"
FILE_DEUDAS = "deudas.csv"
FILE_CAT = "categorias.csv"

# --- TUS LISTAS INICIALES ---
LISTA_INGRESOS = [
    "Honorarios", "Alquiler Tiny", "Alquiler Casa 1", "Alquiler Casa 2",
    "Alquiler Estudio", "Alquiler Castañeda", "Colegio San Francisco",
    "Colegio del Huerto", "Ribeiro", "Populorum", "Prestamos"
]

LISTA_EGRESOS = [
    "Alquiler Depto", "Expensas Depto", "Ejesa Depto", "Cochera",
    "Diferencia Alimentos Mes", "Valen", "Alquiler Sergio",
    "Gastos Sergio", "Alimento Sai", "Compras Víveres", "Universidad"
]

# --- FUNCIONES DE CARGA Y GUARDADO ---
def cargar_datos():
    # 1. Movimientos
    if os.path.exists(FILE_MOV):
        df_mov = pd.read_csv(FILE_MOV)
    else:
        df_mov = pd.DataFrame(columns=["Fecha", "Tipo", "Concepto", "Monto", "Notas"])
    
    # 2. Deudas
    if os.path.exists(FILE_DEUDAS):
        df_deudas = pd.read_csv(FILE_DEUDAS)
    else:
        df_deudas = pd.DataFrame(columns=["Descripcion", "Monto", "Vencimiento", "Estado"])
    
    # 3. Categorías (Si no existe, creamos el archivo con tus listas)
    if os.path.exists(FILE_CAT):
        df_cat = pd.read_csv(FILE_CAT)
    else:
        datos_cat = []
        for i in LISTA_INGRESOS: datos_cat.append({"Concepto": i, "Tipo": "Ingreso"})
        for e in LISTA_EGRESOS: datos_cat.append({"Concepto": e, "Tipo": "Egreso"})
        df_cat = pd.DataFrame(datos_cat)
        df_cat.to_csv(FILE_CAT, index=False)
        
    return df_mov, df_deudas, df_cat

def guardar_movimiento(fecha, tipo, concepto, monto, notas):
    df_mov, _, _ = cargar_datos()
    nuevo = pd.DataFrame([{"Fecha": fecha, "Tipo": tipo, "Concepto": concepto, "Monto": monto, "Notas": notas}])
    pd.concat([df_mov, nuevo], ignore_index=True).to_csv(FILE_MOV, index=False)

def guardar_deuda(desc, monto, venc, estado):
    _, df_deudas, _ = cargar_datos()
    nuevo = pd.DataFrame([{"Descripcion": desc, "Monto": monto, "Vencimiento": venc, "Estado": estado}])
    pd.concat([df_deudas, nuevo], ignore_index=True).to_csv(FILE_DEUDAS, index=False)

def agregar_categoria_nueva(nombre, tipo):
    _, _, df_cat = cargar_datos()
    if nombre not in df_cat["Concepto"].values:
        nuevo = pd.DataFrame([{"Concepto": nombre, "Tipo": tipo}])
        pd.concat([df_cat, nuevo], ignore_index=True).to_csv(FILE_CAT, index=False)
        return True
    return False

# --- INTERFAZ DE LA APLICACIÓN ---
st.title("💰 Control de Finanzas")
df_mov, df_deudas, df_cat = cargar_datos()

# Menú de navegación
menu = st.radio("Ir a:", ["Panel Principal", "Cargar Movimiento", "Gestión de Deudas", "Configuración"], horizontal=True)
st.markdown("---")

# ---------------- SECCIÓN 1: PANEL PRINCIPAL ----------------
if menu == "Panel Principal":
    st.header("📊 Resumen del Mes")
    
    # Alertas de Deudas (Lo más importante primero)
    pendientes = df_deudas[df_deudas["Estado"] == "Pendiente"]
    if not pendientes.empty:
        hoy = date.today()
        hay_alertas = False
        st.subheader("🔔 Vencimientos Pendientes")
        
        for idx, row in pendientes.iterrows():
            venc = datetime.strptime(str(row["Vencimiento"]), "%Y-%m-%d").date()
            dias_restantes = (venc - hoy).days
            
            msg = f"{row['Descripcion']} (${row['Monto']})"
            
            if dias_restantes < 0:
                st.error(f"🚨 ¡VENCIDA! {msg} (Era para el {venc})")
                hay_alertas = True
            elif dias_restantes <= 3:
                st.warning(f"⚠️ PRÓXIMA: {msg} (Vence en {dias_restantes} días)")
                hay_alertas = True
        
        if not hay_alertas:
            st.success("No tienes deudas urgentes para los próximos 3 días.")
    
    st.markdown("---")
    
    # Totales
    total_in = df_mov[df_mov["Tipo"]=="Ingreso"]["Monto"].sum()
    total_eg = df_mov[df_mov["Tipo"]=="Egreso"]["Monto"].sum()
    saldo = total_in - total_eg
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Ingresos", f"${total_in:,.0f}")
    col2.metric("Egresos", f"${total_eg:,.0f}")
    col3.metric("Saldo Disponible", f"${saldo:,.0f}", delta_color="normal")

    # Tabla últimos movimientos
    st.subheader("Últimos movimientos")
    st.dataframe(df_mov.tail(5).sort_index(ascending=False), use_container_width=True)


# ---------------- SECCIÓN 2: CARGAR MOVIMIENTO ----------------
elif menu == "Cargar Movimiento":
    st.header("📝 Nuevo Ingreso o Gasto")
    
    tipo = st.radio("Tipo", ["Ingreso", "Egreso"], horizontal=True)
    
    # Filtrar categorías según el tipo
    lista_opciones = df_cat[df_cat["Tipo"] == tipo]["Concepto"].tolist()
    lista_opciones.sort()
    
    with st.form("form_gasto"):
        concepto = st.selectbox("Selecciona Concepto", lista_opciones)
        monto = st.number_input("Monto", min_value=0.0, step=100.0)
        notas = st.text_input("Nota (Opcional)")
        fecha = st.date_input("Fecha", date.today())
        
        btn_guardar = st.form_submit_button("Guardar", type="primary")
        
        if btn_guardar:
            if monto > 0:
                guardar_movimiento(fecha, tipo, concepto, monto, notas)
                st.success(f"✅ Guardado: {concepto} - ${monto}")
                st.rerun()
            else:
                st.error("El monto debe ser mayor a 0")

# ---------------- SECCIÓN 3: GESTIÓN DE DEUDAS ----------------
elif menu == "Gestión de Deudas":
    st.header("💳 Control de Deudas")
    
    with st.expander("➕ Agregar Nueva Deuda (Click aquí)"):
        with st.form("form_deuda"):
            d_desc = st.text_input("Descripción (Ej: Prestamo Juan)")
            d_monto = st.number_input("Monto a pagar", min_value=0.0)
            d_venc = st.date_input("Fecha Vencimiento")
            if st.form_submit_button("Agendar Deuda"):
                guardar_deuda(d_desc, d_monto, d_venc, "Pendiente")
                st.success("Deuda agendada.")
                st.rerun()
    
    st.subheader("Listado de Pendientes")
    pendientes = df_deudas[df_deudas["Estado"] == "Pendiente"]
    
    if not pendientes.empty:
        for idx, row in pendientes.iterrows():
            col1, col2, col3 = st.columns([3, 2, 2])
            col1.write(f"**{row['Descripcion']}**")
            col2.write(f"Vence: {row['Vencimiento']}")
            if col3.button(f"Pagar ${row['Monto']}", key=f"pay_{idx}"):
                df_deudas.at[idx, "Estado"] = "Pagado"
                df_deudas.to_csv(FILE_DEUDAS, index=False)
                st.balloons()
                st.rerun()
    else:
        st.info("¡No tienes deudas pendientes!")

# ---------------- SECCIÓN 4: CONFIGURACIÓN ----------------
elif menu == "Configuración":
    st.header("⚙️ Agregar Categorías")
    st.write("Si te falta algún concepto en la lista, agrégalo aquí.")
    
    c_nombre = st.text_input("Nombre del nuevo concepto (Ej: Veterinaria)")
    c_tipo = st.radio("¿Es ingreso o gasto?", ["Ingreso", "Egreso"])
    
    if st.button("Agregar a mi lista"):
        if c_nombre:
            if agregar_categoria_nueva(c_nombre, c_tipo):
                st.success(f"¡Listo! Ahora '{c_nombre}' aparecerá en la lista de {c_tipo}s.")
            else:
                st.warning("Esa categoría ya existe.")
        else:
            st.error("Escribe un nombre primero.")