"""
数据获取模块 - 使用 ORATS API (延迟数据)
"""

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Tuple, Optional, List

from config import (
    ORATS_API_TOKEN, ORATS_BASE_URL,
    INDEX_ETF, DEFAULT_BASKET,
    TARGET_DTE_MIN, TARGET_DTE_MAX
)


class ORATSAPI:
    """ORATS API 封装类（延迟数据版本）"""
    
    def __init__(self, token: str = ORATS_API_TOKEN, base_url: str = ORATS_BASE_URL):
        self.token = token
        self.base_url = base_url
    
    def _request(self, endpoint: str, params: Dict = None) -> Dict:
        """发送 API 请求"""
        url = f"{self.base_url}{endpoint}"
        
        if params is None:
            params = {}
        params["token"] = self.token
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            print(f"  API 请求失败: {e}")
            return {}
        except Exception as e:
            print(f"  请求异常: {e}")
            return {}
    
    def get_summaries(self, ticker: str) -> Optional[Dict]:
        """
        获取 IV 汇总数据（延迟版本，不带 /live/）
        """
        # 注意：不是 /live/summaries，而是 /summaries
        data = self._request("/summaries", {"ticker": ticker})
        
        if data and "data" in data and len(data["data"]) > 0:
            return data["data"][0]
        return None
    
    def get_strikes(self, ticker: str) -> pd.DataFrame:
        """获取期权链"""
        data = self._request("/strikes", {"ticker": ticker})
        
        if data and "data" in data:
            return pd.DataFrame(data["data"])
        return pd.DataFrame()
    
    def get_monies_implied(self, ticker: str) -> pd.DataFrame:
        """获取隐含波动率曲面"""
        data = self._request("/monies/implied", {"ticker": ticker})
        
        if data and "data" in data:
            return pd.DataFrame(data["data"])
        return pd.DataFrame()
    
    def get_hist_summaries(self, ticker: str, trade_date: str = None) -> Optional[Dict]:
        """
        获取历史汇总数据
        如果 trade_date 为空，返回最新数据
        """
        params = {"ticker": ticker}
        if trade_date:
            params["tradeDate"] = trade_date
        
        data = self._request("/hist/summaries", params)
        
        if data and "data" in data and len(data["data"]) > 0:
            # 返回最新的一条
            return data["data"][-1]
        return None


def get_atm_iv(api: ORATSAPI, ticker: str) -> Tuple[Optional[float], Optional[float]]:
    """
    获取 ATM IV
    
    尝试顺序：
    1. /summaries（延迟实时）
    2. /hist/summaries（历史，取最新）
    
    返回: (iv30d, 当前股价)
    """
    # 方法 1: 尝试 summaries 端点
    summary = api.get_summaries(ticker)
    
    if summary:
        iv = summary.get("iv30d")
        price = summary.get("stockPrice")
        if iv and price:
            return iv, price
    
    # 方法 2: 尝试 hist/summaries 端点（取最新日期）
    hist_summary = api.get_hist_summaries(ticker)
    
    if hist_summary:
        iv = hist_summary.get("iv30d")
        price = hist_summary.get("stockPrice")
        if iv and price:
            return iv, price
    
    return None, None


def get_all_ivs(basket: Dict[str, float] = DEFAULT_BASKET,
                index_ticker: str = INDEX_ETF) -> Dict:
    """
    获取指数和所有成分股的 IV
    """
    api = ORATSAPI()
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "index": {"ticker": index_ticker, "iv": None, "price": None},
        "components": {},
    }
    
    # 1. 获取指数 IV
    print(f"获取 {index_ticker} IV...")
    idx_iv, idx_price = get_atm_iv(api, index_ticker)
    
    result["index"]["iv"] = idx_iv
    result["index"]["price"] = idx_price
    
    if idx_iv:
        print(f"  ✓ {index_ticker}: IV = {idx_iv:.2%}, 价格 = ${idx_price:.2f}")
    else:
        print(f"  ✗ {index_ticker}: 获取失败!")
    
    # 2. 获取成分股 IV
    total = len(basket)
    
    for i, (ticker, weight) in enumerate(basket.items()):
        print(f"获取 {ticker} IV ({i+1}/{total})...")
        
        iv, price = get_atm_iv(api, ticker)
        
        result["components"][ticker] = {
            "weight": weight,
            "iv": iv,
            "price": price
        }
        
        if iv:
            print(f"  ✓ {ticker}: IV = {iv:.2%}")
        else:
            print(f"  ✗ {ticker}: 获取失败")
    
    return result


# ========== 测试 ==========
if __name__ == "__main__":
    print("=" * 60)
    print("测试 ORATS API（延迟数据）")
    print("=" * 60)
    
    api = ORATSAPI()
    
    # 测试 1: Summaries 端点（不带 live）
    print("\n1. 测试 /summaries 端点...")
    summary = api.get_summaries("SPY")
    if summary:
        print(f"   ✓ 成功!")
        print(f"   股价: ${summary.get('stockPrice', 'N/A')}")
        print(f"   IV 30d: {summary.get('iv30d', 0):.2%}")
    else:
        print("   ✗ 失败，尝试历史端点...")
    
    # 测试 2: Hist Summaries 端点
    print("\n2. 测试 /hist/summaries 端点...")
    hist = api.get_hist_summaries("SPY")
    if hist:
        print(f"   ✓ 成功!")
        print(f"   日期: {hist.get('tradeDate', 'N/A')}")
        print(f"   股价: ${hist.get('stockPrice', 'N/A')}")
        print(f"   IV 30d: {hist.get('iv30d', 0):.2%}")
    else:
        print("   ✗ 失败")
    
    # 测试 3: Strikes 端点
    print("\n3. 测试 /strikes 端点...")
    strikes = api.get_strikes("SPY")
    if not strikes.empty:
        print(f"   ✓ 成功! 获取到 {len(strikes)} 个期权")
    else:
        print("   ✗ 失败")
    
    # 测试 4: Monies Implied 端点
    print("\n4. 测试 /monies/implied 端点...")
    monies = api.get_monies_implied("SPY")
    if not monies.empty:
        print(f"   ✓ 成功! 获取到 {len(monies)} 行数据")
        print(f"   列名: {list(monies.columns)[:8]}...")
    else:
        print("   ✗ 失败")
    
    # 测试 5: 完整获取 ATM IV
    print("\n5. 测试获取 SPY ATM IV...")
    iv, price = get_atm_iv(api, "SPY")
    if iv:
        print(f"   ✓ SPY IV (30d): {iv:.2%}")
        print(f"   当前价格: ${price:.2f}")
    else:
        print("   ✗ 失败")
    
    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)