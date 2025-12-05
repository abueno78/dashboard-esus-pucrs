import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from datetime import datetime, date
import io
import warnings
import unicodedata
import os

warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURAÇÃO
# ============================================================================

# Configurar página
st.set_page_config(
    page_title="Dashboard e-SUS - PUCRS",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS customizado
st.markdown("""
<style>
    /* Estilos globais */
    .main-header {
        font-size: 2.5rem;
        color: #00529B;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        color: #003366;
        font-size: 1.2rem;
        margin-bottom: 2rem;
        text-align: center;
    }
    .stButton button {
        background-color: #00529B;
        color: white;
        border-radius: 5px;
    }
    .stButton button:hover {
        background-color: #003366;
    }
    /* Cards de métricas */
    .metric-card {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #00529B;
        margin-bottom: 15px;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

def normalizar_texto(texto):
    """Remove acentos e converte para minúsculo."""
    if pd.isna(texto):
        return ''
    texto = str(texto)
    texto = unicodedata.normalize('NFKD', texto)
    texto = ''.join([c for c in texto if not unicodedata.combining(c)])
    return texto.lower().strip()

def converter_competencia(competencia_str):
    """Converte 'dez/24' para data."""
    if pd.isna(competencia_str):
        return None
    
    competencia_str = str(competencia_str).strip().lower()
    meses = {
        'jan': 1, 'fev': 2, 'mar': 3, 'abr': 4, 'mai': 5, 'jun': 6,
        'jul': 7, 'ago': 8, 'set': 9, 'out': 10, 'nov': 11, 'dez': 12
    }
    
    try:
        if '/' in competencia_str:
            mes_str, ano_str = competencia_str.split('/')
        else:
            return None
        
        mes = meses.get(mes_str[:3])
        if not mes:
            return None
        
        ano = 2000 + int(ano_str) if len(ano_str) == 2 else int(ano_str)
        return date(ano, mes, 1)
    except:
        return None

def criar_dados_exemplo():
    """Gera dados de exemplo para demonstração."""
    np.random.seed(42)
    competencias = ['dez/24', 'jan/25', 'fev/25', 'mar/25', 'abr/25', 'mai/25']
    profissionais = ['Enfermeiro', 'Médico', 'Dentista', 'Técnico Enfermagem']
    ines = ['INE001', 'INE002', 'INE003']
    
    dados = []
    for competencia in competencias:
        for ine in ines:
            for prof in profissionais:
                base = {
                    'Enfermeiro': 150, 'Médico': 80, 
                    'Dentista': 45, 'Técnico Enfermagem': 120
                }
                valor = base[prof] + np.random.randint(-20, 20)
                dados.append({
                    'INE': ine,
                    'Equipe': f'EQ{np.random.randint(1, 3)}',
                    'CNS': f'CNS{np.random.randint(10000, 99999)}',
                    'Profissional': prof,
                    'Competência': competencia,
                    'Valor': max(10, valor)
                })
    
    df = pd.DataFrame(dados)
    return df

def processar_arquivo(uploaded_file):
    """Processa arquivo CSV de forma robusta."""
    try:
        # Ler conteúdo
        content = uploaded_file.read()
        if isinstance(content, bytes):
            content = content.decode('utf-8', errors='ignore')
        
        # Dividir linhas
        lines = [line.strip() for line in content.split('\n') if line.strip()]
        
        # Encontrar cabeçalho
        for i, line in enumerate(lines):
            line_lower = normalizar_texto(line)
            if all(x in line_lower for x in ['ine', 'profissional', 'valor']):
                cabecalho_idx = i
                break
        else:
            cabecalho_idx = 0
        
        # Processar dados
        delim = ';' if ';' in lines[cabecalho_idx] else ','
        dados = []
        
        for line in lines[cabecalho_idx+1:]:
            if delim in line:
                campos = line.split(delim)
                if len(campos) >= 4:
                    # Garantir 6 campos
                    campos = campos[:6] + [''] * (6 - len(campos))
                    dados.append(campos[:6])
        
        if dados:
            # Criar DataFrame
            cabecalho = lines[cabecalho_idx].split(delim)[:6]
            nomes_padrao = ['INE', 'Equipe', 'CNS', 'Profissional', 'Competência', 'Valor']
            
            # Usar nomes padrão se o cabeçalho não tiver 6 colunas
            if len(cabecalho) < 6:
                cabecalho = nomes_padrao
            
            df = pd.DataFrame(dados, columns=cabecalho[:6])
            
            # Converter Valor para numérico
            if 'Valor' in df.columns:
                df['Valor'] = pd.to_numeric(df['Valor'], errors='coerce')
                df = df.dropna(subset=['Valor'])
            
            return df
    except Exception as e:
        st.error(f"Erro: {str(e)}")
    
    return None

# ============================================================================
# INTERFACE PRINCIPAL
# ============================================================================

def main():
    """Função principal da aplicação."""
    
    # Logo e título
    col1, col2, col3 = st.columns([1, 3, 1])
    with col2:
        st.markdown('<h1 class="main-header">Dashboard e-SUS APS</h1>', unsafe_allow_html=True)
        st.markdown('<p class="sub-header">Escola de Saúde e Vida - PUCRS</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.image("https://www.pucrs.br/wp-content/themes/pucrs-responsivo/images/logo-pucrs.png", 
                width=150)
        st.header("📁 Carregar Dados")
        
        # Upload de arquivo
        uploaded_file = st.file_uploader(
            "Selecione um arquivo CSV",
            type=['csv'],
            help="Formato: INE;Equipe;CNS;Profissional;Competência;Valor"
        )
        
        # Botão para dados de exemplo
        if st.button("📊 Usar Dados de Exemplo", use_container_width=True):
            df = criar_dados_exemplo()
            st.session_state['df'] = df
            st.success(f"✅ {len(df)} registros carregados")
            st.rerun()
        
        # Processar upload
        if uploaded_file is not None:
            with st.spinner("Processando..."):
                df = processar_arquivo(uploaded_file)
                if df is not None:
                    st.session_state['df'] = df
                    st.success(f"✅ {len(df)} registros carregados")
                    st.rerun()
                else:
                    st.error("❌ Erro ao processar arquivo")
        
        # Filtros se houver dados
        if 'df' in st.session_state:
            st.divider()
            st.header("🔍 Filtros")
            
            df = st.session_state['df']
            
            # Filtro por Profissional
            if 'Profissional' in df.columns:
                profs = sorted(df['Profissional'].unique())
                selected_profs = st.multiselect(
                    "Profissionais",
                    profs,
                    default=profs[:min(3, len(profs))]
                )
            
            # Filtro por Competência
            if 'Competência' in df.columns:
                comps = sorted(df['Competência'].unique())
                selected_comps = st.multiselect(
                    "Competências",
                    comps,
                    default=comps
                )
            
            if st.button("Aplicar Filtros", use_container_width=True):
                # Aplicar filtros (simplificado para deploy)
                st.rerun()
    
    # Conteúdo principal
    if 'df' not in st.session_state:
        # Tela inicial
        st.info("👈 **Carregue um arquivo CSV ou use dados de exemplo**")
        
        with st.expander("📋 Formato do arquivo CSV"):
            st.markdown("""
            **Colunas necessárias:**
            ```
            INE;Equipe;CNS;Profissional;Competência;Valor
            ```
            
            **Exemplo:**
            ```csv
            INE;Equipe;CNS;Profissional;Competência;Valor
            INE001;EQ1;CNS12345;Enfermeiro;dez/24;150
            INE002;EQ2;CNS67890;Médico;jan/25;80
            ```
            
            **Formatos suportados:**
            - Delimitador: `;` ou `,`
            - Competência: `dez/24`, `jan/25`, etc.
            """)
        
        return
    
    # Dados carregados
    df = st.session_state['df']
    
    # Métricas
    st.subheader("📊 Métricas Gerais")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Registros", len(df))
    with col2:
        st.metric("Profissionais", df['Profissional'].nunique() if 'Profissional' in df.columns else 0)
    with col3:
        st.metric("Unidades (INE)", df['INE'].nunique() if 'INE' in df.columns else 0)
    with col4:
        st.metric("Valor Total", f"{df['Valor'].sum():,.0f}" if 'Valor' in df.columns else "0")
    
    # Tabs principais
    tab1, tab2, tab3 = st.tabs(["📈 Série Temporal", "📊 Análise por Profissional", "📋 Dados"])
    
    with tab1:
        # Série Temporal
        if 'Competência' in df.columns and 'Valor' in df.columns:
            st.subheader("📈 Evolução Temporal")
            
            # Filtro para o gráfico
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                if 'Profissional' in df.columns:
                    profs = sorted(df['Profissional'].unique())
                    selected = st.multiselect(
                        "Selecione profissionais:",
                        profs,
                        default=profs[:min(2, len(profs))],
                        key="temp_prof"
                    )
            
            # Preparar dados
            df_temp = df.copy()
            if selected and 'Profissional' in df_temp.columns:
                df_temp = df_temp[df_temp['Profissional'].isin(selected)]
            
            # Agrupar
            if selected and len(selected) > 1:
                df_group = df_temp.groupby(['Competência', 'Profissional'])['Valor'].sum().reset_index()
            else:
                df_group = df_temp.groupby('Competência')['Valor'].sum().reset_index()
                df_group['Profissional'] = 'Total'
            
            # Ordenar por competência
            df_group['Comp_Ord'] = df_group['Competência'].apply(lambda x: converter_competencia(x))
            df_group = df_group.dropna(subset=['Comp_Ord']).sort_values('Comp_Ord')
            
            # Gráfico
            if len(df_group) > 0:
                if len(selected) > 1:
                    fig = px.line(df_group, x='Competência', y='Valor', color='Profissional',
                                 title="Evolução por Profissional", markers=True)
                else:
                    fig = px.line(df_group, x='Competência', y='Valor',
                                 title="Evolução Temporal", markers=True)
                
                fig.update_layout(height=500)
                st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        # Análise por Profissional
        if 'Profissional' in df.columns and 'Valor' in df.columns:
            st.subheader("📊 Estatísticas por Profissional")
            
            # Calcular estatísticas
            stats = df.groupby('Profissional')['Valor'].agg([
                ('Total', 'sum'),
                ('Média', 'mean'),
                ('Mínimo', 'min'),
                ('Máximo', 'max'),
                ('Contagem', 'count')
            ]).round(2).reset_index()
            
            # Gráfico de barras
            fig = px.bar(stats, x='Profissional', y='Total',
                        title="Valor Total por Profissional",
                        text='Total')
            fig.update_traces(texttemplate='%{text:,.0f}', textposition='outside')
            st.plotly_chart(fig, use_container_width=True)
            
            # Tabela
            st.dataframe(
                stats.style.format({
                    'Total': '{:,.0f}',
                    'Média': '{:,.1f}',
                    'Mínimo': '{:,.0f}',
                    'Máximo': '{:,.0f}',
                    'Contagem': '{:,.0f}'
                }),
                use_container_width=True
            )
    
    with tab3:
        # Dados completos
        st.subheader("📋 Dados Completos")
        st.dataframe(df, use_container_width=True, height=400)
        
        # Exportação
        st.subheader("📥 Exportar Dados")
        col_e1, col_e2 = st.columns(2)
        
        with col_e1:
            csv = df.to_csv(index=False, sep=';', encoding='utf-8')
            st.download_button(
                "💾 Baixar CSV",
                csv,
                "esus_dados.csv",
                "text/csv"
            )
        
        with col_e2:
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, index=False)
            st.download_button(
                "📗 Baixar Excel",
                output.getvalue(),
                "esus_dados.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    
    # Rodapé
    st.divider()
    st.caption(f"🏥 Escola de Saúde e Vida - PUCRS | 📅 {datetime.now().strftime('%d/%m/%Y %H:%M')}")

# ============================================================================
# EXECUÇÃO
# ============================================================================

if __name__ == "__main__":
    main()