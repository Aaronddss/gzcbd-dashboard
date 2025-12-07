import streamlit as st
import pandas as pd
import numpy as np
import pydeck as pdk
import h3

# ==========================================
# 1. 页面配置
# ==========================================
st.set_page_config(
    page_title="广州商业潜能指挥舱 V4.6", 
    layout="wide", 
    initial_sidebar_state="expanded"
)

# ==========================================
# 2. 修复版 CSS (精准手术，不误伤图标)
# ==========================================
st.markdown("""
    <style>
        /* 引入高级字体 */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=JetBrains+Mono:wght@500;700&display=swap');

        /* 1. 全局基础设置 (只针对容器，不针对所有标签，防止破坏图标) */
        .stApp {
            background-color: #0E1117 !important;
            font-family: "Inter", "Microsoft YaHei", sans-serif;
            color: #E6EDF3;
        }
        
        /* 2. 侧边栏美化 */
        section[data-testid="stSidebar"] {
            background-color: #161B22 !important;
            border-right: 1px solid #30363D;
        }
        
        /* 3. 标题颜色强制变白 */
        h1, h2, h3, h4, p, label {
            color: #E6EDF3 !important;
        }
        
        /* 4. 【关键修复】下拉框 (Selectbox) 样式 */
        /* 输入框本体 */
        div[data-baseweb="select"] > div {
            background-color: #21262D !important;
            border-color: #30363D !important;
            color: #E6EDF3 !important;
        }
        /* 下拉菜单弹出层 */
        div[data-baseweb="popover"] {
            background-color: #161B22 !important;
            border: 1px solid #30363D;
        }
        /* 下拉选项文字 */
        div[data-baseweb="menu"] div {
            color: #E6EDF3 !important;
        }
        /* 修复下拉框里的 SVG 图标颜色 */
        div[data-baseweb="select"] svg {
            fill: #E6EDF3 !important;
        }

        /* 5. KPI 指标卡片化 */
        div[data-testid="metric-container"] {
            background-color: #21262D;
            border: 1px solid #30363D;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }

        /* 6. 数字字体优化 */
        div[data-testid="stMetricValue"] {
            font-family: "JetBrains Mono", monospace !important;
            font-size: 28px !important;
            color: #58A6FF !important;
        }
        div[data-testid="stMetricLabel"] {
            color: #8B949E !important;
            font-size: 13px !important;
        }

        /* 7. 下载按钮样式 */
        .stDownloadButton button {
            background-color: #238636 !important;
            color: #FFFFFF !important;
            border: 1px solid rgba(240, 246, 252, 0.1);
        }
        
        /* 8. Expander 样式修复 (解决乱码的关键) */
        .streamlit-expanderHeader {
            background-color: #161B22 !important;
            color: #E6EDF3 !important;
            font-family: "Inter", "Microsoft YaHei", sans-serif; /* 仅对文字部分应用字体 */
        }
        /* 排除图标字体，防止乱码 */
        .streamlit-expanderHeader svg {
            color: #E6EDF3 !important;
        }

        /* 隐藏多余元素 */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
    </style>
""", unsafe_allow_html=True)

# ==========================================
# 3. 侧边栏 & 标题
# ==========================================
st.sidebar.header("🎛️ 策略控制台")
st.sidebar.markdown("---")
budget = st.sidebar.slider("💳 日预算上限 (CNY)", 10000, 200000, 75000, step=5000)
target_roi = st.sidebar.slider("📊 目标 ROI (门槛)", 2.0, 12.0, 6.5, step=0.5)
# 这里的下拉框现在应该清晰可见了
hex_res = st.sidebar.selectbox("🕸️ 网格精度", [8, 9], index=1)

st.title("🏙️ 广州 CBD 商业决策指挥舱")
st.markdown("<div style='color: #8B949E; margin-bottom: 20px;'>🚀 Enterprise V4.6 | <span style='color:#58A6FF'>Bug Fix & UI Polish</span></div>", unsafe_allow_html=True)

# ==========================================
# 4. 数据生成
# ==========================================
@st.cache_data
def generate_smart_data(res):
    center_lat, center_lon = 23.120, 113.320
    data = []
    for _ in range(3000): 
        lat = center_lat + np.random.normal(0, 0.045)
        lon = center_lon + np.random.normal(0, 0.045)
        dist = np.sqrt((lat - center_lat)**2 + (lon - center_lon)**2) * 100
        
        traffic = int(max(5000, 500000 - dist * 80000) * np.random.uniform(0.6, 1.4))
        rent = int(max(8000, 150000 - dist * 30000) * np.random.uniform(0.8, 1.2))
        competitors = int(max(0, 30 - dist * 5) * np.random.uniform(0.5, 1.5))
        
        if traffic > 5000 and rent > 5000:
            hex_id = h3.latlng_to_cell(lat, lon, res)
            data.append({"lat": lat, "lon": lon, "hex_id": hex_id, "traffic": traffic, "rent": rent, "competitors": competitors})
    return pd.DataFrame(data)

raw_df = generate_smart_data(hex_res)

# ==========================================
# 5. 核心计算
# ==========================================
df_hex = raw_df.groupby("hex_id").agg({"traffic": "sum", "rent": "mean", "competitors": "mean"}).reset_index()
df_hex["score"] = (df_hex["traffic"] / (df_hex["rent"] + 1)) * (30 / (df_hex["competitors"] + 1))
df_hex["score"] = df_hex["score"].clip(0, 100)
df_hex["elevation"] = df_hex["score"] * 5 

def get_status_text(row):
    if row['rent'] > budget: return "❌ 超预算 (Risk)"
    elif row['score'] > target_roi * 3: return "✅ Alpha 推荐"
    else: return "🔵 普通点位"

def get_color(row):
    if row['rent'] > budget: return [239, 83, 80, 180] 
    elif row['score'] > target_roi * 3: return [255, 215, 0, 200] 
    else: return [33, 150, 243, 160] 

df_hex["color"] = df_hex.apply(get_color, axis=1)
df_hex["status"] = df_hex.apply(get_status_text, axis=1)

# ==========================================
# 6. KPI 仪表盘
# ==========================================
valid_df = df_hex[(df_hex['rent'] <= budget) & (df_hex['score'] > target_roi * 3)]
c1, c2, c3, c4 = st.columns(4)
c1.metric("📍 扫描网格", f"{len(df_hex):,}")
c2.metric("🚫 资金预警", f"{len(df_hex[df_hex['rent'] > budget])}")
c3.metric("💎 核心资产", f"{len(valid_df)}")
c4.metric("💰 综合 ROI", f"{valid_df['score'].mean():.2f}")

st.write("") 

# ==========================================
# 7. 地图渲染
# ==========================================
layer = pdk.Layer(
    "H3HexagonLayer",
    df_hex,
    get_hexagon="hex_id",
    get_fill_color="color",
    get_elevation="elevation",
    elevation_scale=3,
    elevation_range=[0, 1000],
    pickable=True,
    extruded=True,
    coverage=0.85,
    material={"ambient": 0.3, "diffuse": 0.6, "shininess": 32, "specularColor": [51, 51, 51]}
)

view_state = pdk.ViewState(latitude=23.120, longitude=113.320, zoom=11, pitch=45, bearing=-15)

tooltip_html = """
    <div style='background: rgba(22, 27, 34, 0.95); color: #E6EDF3; padding: 12px; border-radius: 6px; border: 1px solid #30363D; font-family: "Inter", sans-serif; font-size: 12px; box-shadow: 0 8px 24px rgba(0,0,0,0.5);'>
        <div style='margin-bottom: 5px; color: #8B949E; font-size: 10px;'>HEX ID: {hex_id}</div>
        <div style='font-size: 14px; font-weight: 600; margin-bottom: 8px;'>{status}</div>
        <div style='display: flex; justify-content: space-between;'>
            <span>潜力评分:</span>
            <span style='color: #FFD700; font-weight: bold;'>{score}</span>
        </div>
        <div style='display: flex; justify-content: space-between;'>
            <span>日均曝光:</span>
            <span>{traffic}</span>
        </div>
        <div style='display: flex; justify-content: space-between;'>
            <span>单日租金:</span>
            <span style='color: #FF7B72;'>¥{rent}</span>
        </div>
    </div>
"""

st.pydeck_chart(pdk.Deck(
    map_style="https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
    layers=[layer],
    initial_view_state=view_state,
    tooltip={"html": tooltip_html, "style": {"color": "white"}}
))

# ==========================================
# 8. 交付区
# ==========================================
st.markdown("---")
# 这里的箭头图标现在应该正常显示了，不会出现 keyboard_arrow_down 文字
with st.expander("📊 详细决策报告与数据导出 (Analysis & Export)", expanded=True):
    c1, c2 = st.columns([3, 1])
    with c1:
        st.markdown(f"""
            #### 📢 AI 决策建议
            * **成本风控**: 红色区域代表单日租金超过 **¥{budget}**，已自动触发熔断机制。
            * **机会洞察**: 建议重点考察 **{len(valid_df)}** 个金色 Alpha 网格。
        """)
    with c2:
        st.write("") 
        st.write("") 
        if not valid_df.empty:
            csv = valid_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 导出 CSV 报表",
                data=csv,
                file_name='guangzhou_smart_decision_v4.6.csv',
                mime='text/csv',
            )