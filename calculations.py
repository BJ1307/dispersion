"""
核心计算模块
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional

from config import SIGNAL_THRESHOLDS


def calculate_dirty_correlation(index_iv: float, component_ivs: Dict[str, Dict]) -> Optional[float]:
    """
    计算 Dirty Correlation
    公式: ρ = (σ_index / Σ(w_i × σ_i))²
    """
    if index_iv is None or index_iv <= 0:
        return None
    
    weighted_iv_sum = 0
    total_weight = 0
    
    for ticker, data in component_ivs.items():
        iv = data.get('iv')
        weight = data.get('weight')
        if iv and weight and iv > 0 and weight > 0:
            weighted_iv_sum += weight * iv
            total_weight += weight
    
    if weighted_iv_sum <= 0 or total_weight <= 0:
        return None
    
    # 归一化
    weighted_avg_iv = weighted_iv_sum / total_weight
    
    # Dirty Correlation
    dirty_corr = (index_iv / weighted_avg_iv) ** 2
    
    return dirty_corr


def calculate_implied_correlation(index_iv: float, component_ivs: Dict[str, Dict]) -> Optional[float]:
    """
    计算理论隐含相关性（基于方差分解公式）
    
    公式: ρ = (σ²_Index - Σw_i²σ_i²) / (Σ_i Σ_{j≠i} w_i w_j σ_i σ_j)
    """
    if index_iv is None or index_iv <= 0:
        return None
    
    valid_data = []
    for ticker, data in component_ivs.items():
        iv = data.get('iv')
        weight = data.get('weight')
        if iv and weight and iv > 0 and weight > 0:
            valid_data.append({'ticker': ticker, 'weight': weight, 'iv': iv})
    
    if len(valid_data) < 2:
        return None
    
    # 归一化权重
    total_weight = sum(d['weight'] for d in valid_data)
    for d in valid_data:
        d['weight'] = d['weight'] / total_weight
    
    # Σw_i²σ_i² (方差项)
    variance_term = sum(d['weight']**2 * d['iv']**2 for d in valid_data)
    
    # Σ_i Σ_{j≠i} w_i w_j σ_i σ_j (协方差系数)
    covariance_coef = 0
    for i, d_i in enumerate(valid_data):
        for j, d_j in enumerate(valid_data):
            if i != j:
                covariance_coef += d_i['weight'] * d_j['weight'] * d_i['iv'] * d_j['iv']
    
    if covariance_coef <= 0:
        return None
    
    # 解出隐含相关性
    index_variance = index_iv ** 2
    implied_corr = (index_variance - variance_term) / covariance_coef
    implied_corr = max(-1, min(1, implied_corr))
    
    return implied_corr


def generate_signal(dirty_corr: float) -> Dict:
    """根据 Dirty Correlation 生成交易信号"""
    if dirty_corr is None:
        return {
            "signal": "NO_DATA",
            "action": "数据不足，无法计算",
            "detail": "",
            "strength": 0
        }
    
    thresholds = SIGNAL_THRESHOLDS
    
    if dirty_corr < thresholds["low"]:
        return {
            "signal": "LONG_DISPERSION",
            "action": f"🟢 做多分散度",
            "detail": f"隐含相关性 = {dirty_corr:.3f} < {thresholds['low']}\n"
                     f"策略: 买 SPY 期权 + 卖成分股期权",
            "strength": 1
        }
    elif dirty_corr > thresholds["high"]:
        return {
            "signal": "SHORT_DISPERSION",
            "action": f"🔴 做空分散度",
            "detail": f"隐含相关性 = {dirty_corr:.3f} > {thresholds['high']}\n"
                     f"策略: 卖 SPY 期权 + 买成分股期权",
            "strength": -1
        }
    else:
        return {
            "signal": "NEUTRAL",
            "action": f"⚪ 中性观望",
            "detail": f"隐含相关性 = {dirty_corr:.3f} 在正常范围 [{thresholds['low']}, {thresholds['high']}]",
            "strength": 0
        }


def calculate_all_metrics(iv_data: Dict) -> Dict:
    """计算所有指标"""
    index_iv = iv_data.get("index", {}).get("iv")
    components = iv_data.get("components", {})
    
    # 计算相关性
    dirty_corr = calculate_dirty_correlation(index_iv, components)
    implied_corr = calculate_implied_correlation(index_iv, components)
    
    # 生成信号
    signal = generate_signal(dirty_corr)
    
    # 计算加权平均 IV
    weighted_iv = 0
    total_weight = 0
    for data in components.values():
        if data.get('iv') and data.get('weight'):
            weighted_iv += data['weight'] * data['iv']
            total_weight += data['weight']
    if total_weight > 0:
        weighted_iv /= total_weight
    
    # 统计成功获取的数量
    success_count = sum(1 for d in components.values() if d.get('iv'))
    
    return {
        "timestamp": iv_data.get("timestamp"),
        "index_iv": index_iv,
        "weighted_component_iv": weighted_iv,
        "dirty_correlation": dirty_corr,
        "implied_correlation": implied_corr,
        "signal": signal,
        "data_quality": {
            "total_components": len(components),
            "successful_fetches": success_count,
            "success_rate": success_count / len(components) if components else 0
        }
    }