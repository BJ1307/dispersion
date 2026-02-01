"""
配置文件 - ORATS API
"""

# ========== ORATS API 配置 ==========
ORATS_API_TOKEN = "22d24400-ed78-48fa-bc79-c9f6b281ea29"
ORATS_BASE_URL = "https://api.orats.io/datav2"

# ========== 交易标的配置 ==========
INDEX_ETF = "SPY"

# SPY 前 10 大成分股
DEFAULT_BASKET = {
    "AAPL": 0.072,
    "MSFT": 0.068,
    "NVDA": 0.065,
    "AMZN": 0.038,
    "GOOGL": 0.024,
    "META": 0.026,
    "TSLA": 0.018,
    "JPM": 0.014,
    "V": 0.012,
}
# 总权重: 33.7%

# ========== 期权参数 ==========
TARGET_DTE_MIN = 20
TARGET_DTE_MAX = 60

# ========== 信号阈值 ==========
SIGNAL_THRESHOLDS = {
    "low": 0.35,
    "high": 0.65,
    "exit": 0.50,
}