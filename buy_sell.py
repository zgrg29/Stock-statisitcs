#@title 🚀 TQQQ 双向决策看板 (抄底 vs 抛售) { run: "auto" }
import yfinance as yf
import pandas as pd
import numpy as np
from scipy.stats import norm
from IPython.display import display, HTML

# --- 参数设置 ---
ticker_symbol = "QQQ" #@param {type:"string"}
days_to_expiry = 5 #@param {type:"slider", min:1, max:30, step:1}
confidence_level = 95 #@param {type:"slider", min:80, max:99, step:1}
lookback_period = "1y" #@param ["6mo", "1y", "2y"]

def run_comprehensive_analysis():
    tq = yf.Ticker(ticker_symbol)
    hist = tq.history(period=lookback_period)
    if hist.empty: return print("未能获取数据")
    
    current_price = hist['Close'].iloc[-1]
    rolling_returns = hist['Close'].pct_change(days_to_expiry).dropna()
    std_dev = rolling_returns.std()
    
    # ATR 计算
    high_low = hist['High'] - hist['Low']
    true_range = np.maximum(high_low, np.abs(hist['High'] - hist['Close'].shift()))
    atr = true_range.rolling(14).mean().iloc[-1]
    
    # 隐含波动率 (IV) 获取
    try:
        options = tq.options
        opt_chain = tq.option_chain(options[0])
        iv = opt_chain.puts.iloc[(opt_chain.puts['strike'] - current_price).abs().argsort()[:1]]['impliedVolatility'].iloc[0]
    except:
        iv = std_dev * np.sqrt(252 / (days_to_expiry/5)) # 粗略估算

    # --- 核心概率函数 ---
    def calc_prob(K, direction='down'):
        t = days_to_expiry / 365
        # 修正的期权定价模型概率 (Simplified Delta approximation)
        d2 = (np.log(current_price / K) + (- 0.5 * iv**2) * t) / (iv * np.sqrt(t))
        prob_below = norm.cdf(-d2)
        return prob_below if direction == 'down' else (1 - prob_below)

    # --- 1. 构建抄底表 (Support/Sell Put) ---
    buy_data = [
        ["历史支撑位", current_price * (1 + rolling_returns.quantile((100 - confidence_level) / 100)), f"历史 {confidence_level}% 概率不跌破"],
        ["ATR 支撑", current_price - (atr * np.sqrt(days_to_expiry) * 1.5), "基于近期波动痛点"],
        ["保守 2σ 支撑", current_price * (1 - 2*std_dev), "极低概率跌破位"]
    ]
    df_buy = pd.DataFrame(buy_data, columns=["策略方案", "建议价位", "逻辑参考"])
    df_buy["触发概率"] = df_buy["建议价位"].apply(lambda x: f"{calc_prob(x, 'down'):.2%}")

    # --- 2. 构建抛售表 (Resistance/Sell Call) ---
    sell_data = [
        ["历史阻力位", current_price * (1 + rolling_returns.quantile(confidence_level / 100)), f"历史 {confidence_level}% 概率不突破"],
        ["ATR 阻力", current_price + (atr * np.sqrt(days_to_expiry) * 1.5), "近期波幅上限"],
        ["保守 2σ 阻力", current_price * (1 + 2*std_dev), "极低概率突破位"]
    ]
    df_sell = pd.DataFrame(sell_data, columns=["策略方案", "建议价位", "逻辑参考"])
    df_sell["触发概率"] = df_sell["建议价位"].apply(lambda x: f"{calc_prob(x, 'up'):.2%}")

    # --- 样式定义 ---
    def style_df(df, theme_color):
        return df.style.set_properties(**{
            'text-align': 'center', 'border': '1px solid #444', 'color': 'white', 'padding': '10px'
        }).set_table_styles([
            {'selector': 'th', 'props': [('background-color', theme_color), ('color', 'white')]},
            {'selector': 'td', 'props': [('background-color', '#222')]}
        ])

    # 打印结果
    print(f"\n✨ {ticker_symbol} 市场深度分析 (当前价: ${current_price:.2f} | IV: {iv:.2%})\n")
    
    print("🟢 【抄底/Sell Put】支撑参考：")
    display(style_df(df_buy, '#2e7d32'))
    
    print("\n🔵 【抛售/Sell Call】阻力参考：")
    display(style_df(df_sell, '#1565c0'))

run_comprehensive_analysis()