"""
Dispersion Trading Monitor - Streamlit 网页版
使用 ORATS API

运行: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

from config import INDEX_ETF, DEFAULT_BASKET, SIGNAL_THRESHOLDS
from data_fetcher import get_all_ivs
from calculations import calculate_all_metrics

# 页面配置
st.set_page_config(
    page_title="Dispersion Monitor",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Dispersion Trading Monitor")
st.markdown("**分散度交易监控** - 使用 ORATS API 专业期权数据")

# 侧边栏配置
st.sidebar.header("⚙️ 配置")
st.sidebar.write(f"**指数:** {INDEX_ETF}")
st.sidebar.write(f"**成分股数量:** {len(DEFAULT_BASKET)}")
st.sidebar.write(f"**数据源:** ORATS (15分钟延迟)")

with st.sidebar.expander("📋 成分股权重"):
    for ticker, weight in DEFAULT_BASKET.items():
        st.write(f"{ticker}: {weight:.1%}")

with st.sidebar.expander("📏 信号阈值"):
    st.write(f"做多阈值: < {SIGNAL_THRESHOLDS['low']}")
    st.write(f"做空阈值: > {SIGNAL_THRESHOLDS['high']}")

# 主按钮
if st.button("🔄 获取数据并计算", type="primary", use_container_width=True):
    
    # 获取数据
    with st.spinner("正在从 ORATS 获取数据..."):
        iv_data = get_all_ivs(DEFAULT_BASKET, INDEX_ETF)  # ← 修复：去掉 use_summaries
    
    # 计算指标
    metrics = calculate_all_metrics(iv_data)
    
    # ========== 显示结果 ==========
    
    # 核心指标卡片
    st.subheader("📈 核心指标")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        val = f"{metrics['index_iv']:.1%}" if metrics['index_iv'] else "N/A"
        st.metric(f"{INDEX_ETF} IV", val)
    
    with col2:
        val = f"{metrics['weighted_component_iv']:.1%}" if metrics['weighted_component_iv'] else "N/A"
        st.metric("成分股加权 IV", val)
    
    with col3:
        val = f"{metrics['dirty_correlation']:.3f}" if metrics['dirty_correlation'] else "N/A"
        st.metric("Dirty Correlation", val)
    
    with col4:
        val = f"{metrics['implied_correlation']:.3f}" if metrics['implied_correlation'] else "N/A"
        st.metric("Implied Correlation", val)
    
    # 交易信号
    st.subheader("🎯 交易信号")
    signal = metrics['signal']
    
    if signal['strength'] > 0:
        st.success(f"**{signal['action']}**")
    elif signal['strength'] < 0:
        st.error(f"**{signal['action']}**")
    else:
        st.info(f"**{signal['action']}**")
    
    st.write(signal['detail'])
    
    # 仪表盘图
    st.subheader("📊 相关性仪表")
    
    if metrics['dirty_correlation']:
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=metrics['dirty_correlation'],
            title={'text': "Dirty Correlation", 'font': {'size': 20}},
            delta={'reference': 0.5, 'increasing': {'color': "red"}, 'decreasing': {'color': "green"}},
            gauge={
                'axis': {'range': [0, 1], 'tickwidth': 1},
                'bar': {'color': "darkblue"},
                'bgcolor': "white",
                'borderwidth': 2,
                'steps': [
                    {'range': [0, 0.35], 'color': 'lightgreen', 'name': '做多区'},
                    {'range': [0.35, 0.65], 'color': 'lightyellow', 'name': '中性区'},
                    {'range': [0.65, 1], 'color': 'lightcoral', 'name': '做空区'}
                ],
                'threshold': {
                    'line': {'color': "black", 'width': 4},
                    'thickness': 0.75,
                    'value': metrics['dirty_correlation']
                }
            }
        ))
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
    
    # IV 对比柱状图
    st.subheader("📊 成分股 IV 对比")
    
    iv_chart_data = []
    for ticker, data in iv_data['components'].items():
        if data.get('iv'):
            iv_chart_data.append({
                'ticker': ticker,
                'iv': data['iv'] * 100,
                'weight': data['weight'] * 100
            })
    
    if iv_chart_data:
        df_chart = pd.DataFrame(iv_chart_data)
        
        fig2 = go.Figure()
        fig2.add_trace(go.Bar(
            x=df_chart['ticker'],
            y=df_chart['iv'],
            name='IV (%)',
            marker_color='steelblue'
        ))
        
        if metrics['index_iv']:
            fig2.add_hline(
                y=metrics['index_iv'] * 100,
                line_dash="dash",
                line_color="red",
                annotation_text=f"{INDEX_ETF} IV: {metrics['index_iv']:.1%}"
            )
        
        fig2.update_layout(
            title="成分股隐含波动率",
            xaxis_title="股票",
            yaxis_title="IV (%)",
            height=400
        )
        st.plotly_chart(fig2, use_container_width=True)
    
    # 成分股详情表格
    st.subheader("📋 成分股详情")
    
    table_data = []
    for ticker, data in iv_data['components'].items():
        table_data.append({
            "股票": ticker,
            "权重": f"{data.get('weight', 0):.1%}",
            "IV": f"{data.get('iv', 0):.2%}" if data.get('iv') else "❌ 失败",
            "价格": f"${data.get('price', 0):.2f}" if data.get('price') else "N/A",
        })
    
    st.dataframe(
        pd.DataFrame(table_data),
        use_container_width=True,
        hide_index=True
    )
    
    # 数据质量
    dq = metrics['data_quality']
    st.caption(f"数据质量: {dq['successful_fetches']}/{dq['total_components']} 成功 ({dq['success_rate']:.0%})")

# 页脚
st.markdown("---")
st.caption(f"数据来源: ORATS API (15分钟延迟) | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")