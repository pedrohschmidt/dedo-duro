import streamlit as st
import sqlite3
import pandas as pd
from pathlib import Path
import plotly.express as px

st.set_page_config(page_title='Emendas (2018+)', layout='wide')
st.title('Emendas (2018+) — Portal da Transparência + Câmara/Senado')

DB_PATH = Path('data/emendas.db')

@st.cache_data(ttl=3600)
def query(sql):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(sql, conn)
    conn.close()
    return df

with st.sidebar:
    ano = st.selectbox('Ano', ['Todos'] + list(range(2018, 2026)), index=8)
    tipo = st.selectbox('Tipo de Emenda', ['Todos','INDIVIDUAL','BANCADA','RELATOR','COMISSAO'])

where = 'WHERE 1=1'
if ano != 'Todos':
    where += f" AND e.ano = {ano}"
if tipo != 'Todos':
    where += f" AND e.id_tipo = (SELECT id_tipo FROM tipos_emenda WHERE sigla = '{tipo}')"

q = f"SELECT a.id_autor, a.nome, COALESCE(SUM(p.valor_pago),0) as total_pago FROM autores a LEFT JOIN emendas e ON a.id_autor = e.id_autor LEFT JOIN pagamentos p ON e.id_emenda = p.id_emenda {where} GROUP BY a.id_autor, a.nome ORDER BY total_pago DESC LIMIT 100"
try:
    rank = query(q)
except Exception as e:
    st.error('Erro ao conectar ao banco. Certifique-se de que data/emendas.db existe.')
    st.stop()

st.header('Ranking — Total Pago por Autor')
col1, col2 = st.columns([2,1])
with col1:
    fig = px.bar(rank.head(30), x='nome', y='total_pago', labels={'nome':'Autor','total_pago':'Total Pago (R$)'})
    st.plotly_chart(fig, use_container_width=True)
with col2:
    st.dataframe(rank.head(200))

sel = st.selectbox('Ver detalhes de (por nome)', ['Nenhum'] + rank['nome'].tolist())
if sel and sel != 'Nenhum':
    st.subheader(f'Detalhes — {sel}')
    q3 = f"SELECT e.id_emenda, e.ano, e.programa, e.acao, e.valor_emenda, p.data_pagamento, p.valor_pago, p.municipio, p.beneficiario FROM autores a JOIN emendas e ON a.id_autor = e.id_autor JOIN pagamentos p ON e.id_emenda = p.id_emenda WHERE a.nome = '{sel}' ORDER BY p.data_pagamento DESC"
    df_det = query(q3)
    st.dataframe(df_det)
    st.download_button('Baixar CSV', df_det.to_csv(index=False), file_name=f'detalhes_{sel.replace(" ","_")}.csv')
