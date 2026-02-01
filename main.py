"""
Dispersion Trading Monitor - 命令行版本
使用 ORATS API
"""

from config import DEFAULT_BASKET, INDEX_ETF
from data_fetcher import get_all_ivs
from calculations import calculate_all_metrics


def main():
    print("=" * 60)
    print("📊 Dispersion Trading Monitor (ORATS)")
    print("=" * 60)
    print(f"\n指数: {INDEX_ETF}")
    print(f"成分股: {', '.join(DEFAULT_BASKET.keys())}")
    print(f"权重总计: {sum(DEFAULT_BASKET.values()):.1%}")
    
    # ========== 获取数据 ==========
    print("\n" + "-" * 60)
    print("正在获取期权 IV 数据...")
    print("-" * 60)
    
    iv_data = get_all_ivs(DEFAULT_BASKET, INDEX_ETF)  # 删掉了 use_summaries
    
    # ========== 计算指标 ==========
    metrics = calculate_all_metrics(iv_data)
    
    # ========== 显示结果 ==========
    print("\n" + "=" * 60)
    print("📈 结果")
    print("=" * 60)
    
    # 波动率数据
    print(f"\n【波动率数据】")
    if metrics['index_iv']:
        print(f"  {INDEX_ETF} IV (30d):    {metrics['index_iv']:.2%}")
    else:
        print(f"  {INDEX_ETF} IV:          N/A")
    
    if metrics['weighted_component_iv']:
        print(f"  成分股加权 IV:     {metrics['weighted_component_iv']:.2%}")
    else:
        print(f"  成分股加权 IV:     N/A")
    
    # 相关性指标
    print(f"\n【相关性指标】")
    if metrics['dirty_correlation']:
        print(f"  Dirty Correlation:    {metrics['dirty_correlation']:.4f}")
    else:
        print(f"  Dirty Correlation:    N/A")
    
    if metrics['implied_correlation']:
        print(f"  Implied Correlation:  {metrics['implied_correlation']:.4f}")
    else:
        print(f"  Implied Correlation:  N/A")
    
    # 交易信号
    signal = metrics['signal']
    print(f"\n【交易信号】")
    print(f"  {signal['action']}")
    if signal['detail']:
        for line in signal['detail'].split('\n'):
            print(f"  {line}")
    
    # 数据质量
    dq = metrics['data_quality']
    print(f"\n【数据质量】")
    print(f"  成功获取: {dq['successful_fetches']}/{dq['total_components']} ({dq['success_rate']:.0%})")
    
    # 成分股详情
    print(f"\n【成分股详情】")
    print(f"  {'股票':<8} {'权重':>8} {'IV':>12} {'价格':>12}")
    print(f"  {'-'*44}")
    for ticker, data in iv_data['components'].items():
        weight = f"{data.get('weight', 0):.1%}"
        iv = f"{data.get('iv', 0):.2%}" if data.get('iv') else "N/A"
        price = f"${data.get('price', 0):.2f}" if data.get('price') else "N/A"
        print(f"  {ticker:<8} {weight:>8} {iv:>12} {price:>12}")
    
    print("\n" + "=" * 60)
    print("完成!")
    print("=" * 60)
    
    return metrics


if __name__ == "__main__":
    main()