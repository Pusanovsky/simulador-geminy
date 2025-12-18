import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(
    page_title="AudioMax Simulator V3",
    layout="wide",
    page_icon="🎧"
)

# --- ESTILOS CSS PERSONALIZADOS (MODO ESCURO/NEON) ---
st.markdown("""
<style>
    .metric-card {
        background-color: #1E1E1E;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #4F46E5;
        box-shadow: 2px 2px 10px rgba(0,0,0,0.5);
    }
    .stApp {
        background-color: #0E1117;
    }
</style>
""", unsafe_allow_html=True)

# --- CONSTANTES ---
INITIAL_DOLLAR_RATE = 5.52

SEGMENTS = {
    'all': {'label': 'Todos os Segmentos', 'elasticity': -0.75, 'potential': 5000},
    'audiophiles': {'label': 'Audiophiles Premium (15%)', 'elasticity': -0.30, 'potential': 750},
    'pro': {'label': 'Profissionais Práticos (35%)', 'elasticity': -0.60, 'potential': 1750},
    'sensitive': {'label': 'Sensíveis a Preço (50%)', 'elasticity': -1.20, 'potential': 2500},
}

MONTHS = [
    {'label': 'Jan', 'seasonality': -0.15},
    {'label': 'Fev', 'seasonality': -0.15},
    {'label': 'Mar', 'seasonality': -0.15},
    {'label': 'Abr', 'seasonality': 0.05},
    {'label': 'Mai', 'seasonality': 0.05},
    {'label': 'Jun', 'seasonality': 0.05},
    {'label': 'Jul', 'seasonality': 0.20},
    {'label': 'Ago', 'seasonality': 0.20},
    {'label': 'Set', 'seasonality': 0.20},
    {'label': 'Out', 'seasonality': 0.40},
    {'label': 'Nov', 'seasonality': 0.40},
    {'label': 'Dez', 'seasonality': 0.40},
]

COST_SERVICE_BRL = 8.0

# --- FUNÇÕES DE CÁLCULO ---
def calculate_metrics(price, marketing, month_idx, segment_key, dollar_rate, prod_cost_usd, log_cost_usd, hedge_strategy):
    segment = SEGMENTS[segment_key]
    seasonality = MONTHS[month_idx]['seasonality']
    
    # 1. Câmbio e Hedge
    if hedge_strategy == 'Total (Travado)':
        effective_rate = INITIAL_DOLLAR_RATE
    elif hedge_strategy == 'Parcial (50/50)':
        effective_rate = (dollar_rate + INITIAL_DOLLAR_RATE) / 2
    else: # Nenhum
        effective_rate = dollar_rate
        
    # 2. Custos
    prod_cost_brl = prod_cost_usd * effective_rate
    log_cost_brl = log_cost_usd * effective_rate
    variable_unit_cost = prod_cost_brl + log_cost_brl + COST_SERVICE_BRL
    
    # 3. Demanda
    effective_elasticity = segment['elasticity']
    if seasonality > 0: effective_elasticity *= 0.85
    if seasonality < 0: effective_elasticity *= 1.15
    
    base_price = 200
    base_volume = 500 * (1 if segment_key == 'all' else segment['potential'] / 5000)
    
    price_change_pct = (price - base_price) / base_price
    volume_change_pct = price_change_pct * effective_elasticity
    
    marketing_effect = (np.log(marketing + 1) * 0.15) if marketing > 0 else 0
    
    competitive_effect = 0
    if price < 180: competitive_effect += 0.10
    if price > 240: competitive_effect -= 0.15
    
    estimated_volume = base_volume * (1 + volume_change_pct + marketing_effect + competitive_effect + seasonality)
    estimated_volume = max(0, int(estimated_volume))
    
    # 4. Financeiro
    revenue = price * estimated_volume
    marketing_cost_total = revenue * (marketing / 100)
    operational_costs = (estimated_volume * variable_unit_cost) + (revenue * 0.03)
    total_costs = operational_costs + marketing_cost_total
    
    profit = revenue - total_costs
    margin = (profit / revenue * 100) if revenue > 0 else 0
    market_share = (estimated_volume / SEGMENTS['all']['potential']) * 100
    
    return {
        'volume': estimated_volume,
        'revenue': revenue,
        'profit': profit,
        'margin': margin,
        'market_share': market_share,
        'unit_cost': variable_unit_cost,
        'total_costs': total_costs,
        'effective_rate': effective_rate
    }

# --- BARRA LATERAL (CONTROLES) ---
with st.sidebar:
    st.header("⚙️ Controles de Gestão")
    
    st.subheader("Estratégia Comercial")
    price = st.slider("Preço de Venda (R$)", 100, 400, 200, 5)
    marketing = st.slider("Marketing (% Rec)", 0, 40, 10, 1)
    
    segment_options = list(SEGMENTS.keys())
    segment_labels = [SEGMENTS[k]['label'] for k in segment_options]
    selected_segment_label = st.selectbox("Segmento Alvo", segment_labels)
    segment_key = segment_options[segment_labels.index(selected_segment_label)]
    
    month_labels = [m['label'] for m in MONTHS]
    selected_month_label = st.selectbox("Mês (Sazonalidade)", month_labels)
    month_idx = month_labels.index(selected_month_label)
    
    st.markdown("---")
    st.subheader("Macroeconomia & Custos")
    
    dollar_rate = st.slider("Cotação Dólar (R$)", 4.00, 8.00, 5.52, 0.05)
    hedge = st.selectbox("Hedge Cambial", ["Nenhum (Risco Total)", "Parcial (50/50)", "Total (Travado)"])
    
    prod_cost_usd = st.number_input("Custo Prod. (USD)", 10, 50, 22)
    log_cost_usd = st.number_input("Custo Log. (USD)", 1, 10, 3)

# --- CÁLCULOS ATUAIS ---
metrics = calculate_metrics(price, marketing, month_idx, segment_key, dollar_rate, prod_cost_usd, log_cost_usd, hedge)

# --- UI PRINCIPAL ---
st.title("🎧 AudioMax Simulator V3")
st.markdown("### Painel de Controle Estratégico")

# KPIs
col1, col2, col3, col4 = st.columns(4)
col1.metric("Receita Projetada", f"R$ {metrics['revenue']:,.2f}", delta_color="normal")
col2.metric("Lucro Líquido", f"R$ {metrics['profit']:,.2f}", f"{metrics['margin']:.1f}% Margem")
col3.metric("Custo Unitário (BRL)", f"R$ {metrics['unit_cost']:.2f}", f"USD Ef: {metrics['effective_rate']:.2f}", delta_color="inverse")
col4.metric("Volume Estimado", f"{metrics['volume']} un", f"Share: {metrics['market_share']:.1f}%")

# GRÁFICOS
# Gerar dados para curvas
curve_data = []
for p in range(100, 401, 10):
    m = calculate_metrics(p, marketing, month_idx, segment_key, dollar_rate, prod_cost_usd, log_cost_usd, hedge)
    curve_data.append({'price': p, 'profit': m['profit'], 'revenue': m['revenue'], 'volume': m['volume']})

df_curve = pd.DataFrame(curve_data)

st.markdown("---")
col_g1, col_g2 = st.columns(2)

with col_g1:
    st.subheader("Análise Financeira (Lucro vs Preço)")
    fig_fin = go.Figure()
    fig_fin.add_trace(go.Scatter(x=df_curve['price'], y=df_curve['profit'], mode='lines', name='Lucro', line=dict(color='#10B981', width=3), fill='tozeroy'))
    fig_fin.add_trace(go.Scatter(x=df_curve['price'], y=df_curve['revenue'], mode='lines', name='Receita', line=dict(color='#3B82F6', width=2)))
    fig_fin.add_vline(x=price, line_dash="dash", line_color="red", annotation_text="Preço Atual")
    fig_fin.update_layout(height=300, margin=dict(l=20, r=20, t=30, b=20), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_fin, use_container_width=True)

with col_g2:
    st.subheader("Curva de Demanda")
    fig_dem = go.Figure()
    fig_dem.add_trace(go.Scatter(x=df_curve['price'], y=df_curve['volume'], mode='lines', name='Volume', line=dict(color='#8B5CF6', width=3)))
    fig_dem.add_vline(x=price, line_dash="dash", line_color="red")
    fig_dem.update_layout(height=300, margin=dict(l=20, r=20, t=30, b=20), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig_dem, use_container_width=True)

# ANÁLISE PRESCRITIVA (IA)
st.markdown("### 🧠 Análise Prescritiva de IA")

tips = []
if dollar_rate > 6.0 and hedge == "Nenhum (Risco Total)":
    tips.append(("🔴 CRÍTICO", "Risco cambial alto! O dólar disparou e você está exposto. Considere Hedge ou aumento de preços."))
elif hedge == "Total (Travado)" and dollar_rate < INITIAL_DOLLAR_RATE:
    tips.append(("🟠 ATENÇÃO", "Custo de oportunidade. O dólar caiu, mas você travou uma cotação mais alta com o Hedge."))

if metrics['margin'] < 15:
    tips.append(("🔴 CRÍTICO", f"Margem de {metrics['margin']:.1f}% é insustentável. Aumente o preço ou corte custos."))
elif metrics['margin'] > 55 and metrics['market_share'] < 5:
    tips.append(("🔵 DICA", "Margem muito alta com volume baixo. Considere baixar o preço para ganhar mercado."))

if month_idx >= 9 and price < 210:
    tips.append(("🟢 OPORTUNIDADE", "Alta temporada (Q4). O mercado aceita preços maiores."))

if not tips:
    tips.append(("⚪ ESTÁVEL", "Operação dentro dos parâmetros normais."))

for status, msg in tips:
    st.info(f"**{status}**: {msg}")