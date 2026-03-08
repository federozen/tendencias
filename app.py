import streamlit as st
import pandas as pd
from pytrends.request import TrendReq
import plotly.express as px
import time

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="📈 Radar de Tendencias",
    page_icon="🔥",
    layout="wide"
)

# --- ESTILOS CSS ---
st.markdown("""
    <style>
    .titulo-metrica { font-size: 1.2rem; font-weight: 600; color: #1f77b4; }
    .alerta-error { color: #d62728; font-style: italic; }
    </style>
""", unsafe_allow_html=True)

st.title("🔥 Radar de Tendencias para Redacción")
st.caption("Monitorea qué términos de búsqueda están explotando en Google en tiempo real para definir la agenda.")

# --- BARRA LATERAL (CONTROLES) ---
st.sidebar.header("🎛️ Configuración de Búsqueda")

# Ingreso de palabras clave (hasta 5 máximo permitido por Google Trends)
palabras_input = st.sidebar.text_input(
    "Términos (separados por coma, máx 5)", 
    value="Finalissima, Boca Juniors, River Plate, Scaloneta"
)

# Filtro de tiempo
periodo_opciones = {
    "Últimas 4 horas (Minuto a minuto)": "now 4-H",
    "Último día (Agenda diaria)": "now 1-d",
    "Últimos 7 días (Análisis semanal)": "today 7-d"
}
seleccion_periodo = st.sidebar.selectbox("Periodo de tiempo", list(periodo_opciones.keys()))
timeframe_elegido = periodo_opciones[seleccion_periodo]

# Filtro geográfico
pais = st.sidebar.text_input("País (Código ISO, ej: AR, ES, UY, CL)", value="AR").upper()

buscar = st.sidebar.button("🚀 Analizar Tendencias", type="primary", use_container_width=True)

# --- LÓGICA PRINCIPAL ---
if buscar:
    terminos = [t.strip() for t in palabras_input.split(',') if t.strip()]
    
    if len(terminos) > 5:
        st.sidebar.error("⚠️ Google Trends solo permite comparar hasta 5 términos a la vez.")
    elif not terminos:
        st.sidebar.error("⚠️ Ingresá al menos un término de búsqueda.")
    else:
        with st.spinner('Consultando a Google Trends... (esto puede tomar unos segundos)'):
            try:
                # Inicializar pytrends (tz=180 es UTC-3 para Buenos Aires)
                pytrends = TrendReq(hl='es-AR', tz=180)
                pytrends.build_payload(kw_list=terminos, timeframe=timeframe_elegido, geo=pais)
                
                # 1. Obtener interés a lo largo del tiempo
                df_interes = pytrends.interest_over_time()
                
                if df_interes.empty:
                    st.warning(f"No hay suficientes datos de búsqueda para estos términos en {pais} durante este periodo.")
                else:
                    # Limpiar el dataframe
                    df_interes = df_interes.drop(columns=['isPartial'], errors='ignore')
                    
                    # Graficar con Plotly
                    st.subheader("📊 Interés de búsqueda en el tiempo")
                    fig = px.line(
                        df_interes, 
                        x=df_interes.index, 
                        y=terminos,
                        labels={'value': 'Volumen de búsqueda', 'date': 'Fecha/Hora', 'variable': 'Términos'},
                        template="plotly_white",
                        line_shape="spline" # Suaviza las líneas
                    )
                    fig.update_layout(hovermode="x unified", legend_title_text='Término')
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # 2. Consultas Relacionadas (Temas en aumento)
                    st.markdown("---")
                    st.subheader("💡 Consultas Relacionadas (Ángulos para notas)")
                    st.caption("Qué más está buscando la gente que buscó tus términos (Tópicos en aumento).")
                    
                    consultas_relacionadas = pytrends.related_queries()
                    
                    # Crear columnas dinámicas según la cantidad de términos
                    columnas = st.columns(len(terminos))
                    
                    for idx, termino in enumerate(terminos):
                        with columnas[idx]:
                            st.markdown(f'<div class="titulo-metrica">🔍 {termino}</div>', unsafe_allow_html=True)
                            
                            try:
                                df_rising = consultas_relacionadas[termino]['rising']
                                if df_rising is not None and not df_rising.empty:
                                    # Mostrar solo el top 5 para no saturar
                                    df_mostrar = df_rising.head(5).rename(columns={'query': 'Búsqueda', 'value': 'Aumento %'})
                                    st.dataframe(df_mostrar, hide_index=True, use_container_width=True)
                                else:
                                    st.info("Sin temas en aumento detectados.")
                            except Exception:
                                st.info("Sin datos suficientes.")
                                
            except Exception as e:
                # Pytrends a veces tira error 429 si haces muchas consultas seguidas
                if "429" in str(e):
                    st.error("⚠️ Google bloqueó temporalmente la consulta por exceso de peticiones. Esperá un minuto y volvé a intentar.")
                else:
                    st.error(f"❌ Ocurrió un error al procesar los datos: {e}")