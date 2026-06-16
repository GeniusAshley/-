import os
import requests
import datetime
import streamlit as st
from dotenv import load_dotenv

# Load local environment variables if a .env file exists
load_dotenv()

# --- Page Configuration & Styling ---
st.set_page_config(
    page_title="AI Weather Outfit Advisor",
    page_icon="🧥",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom CSS for a beautiful modern card-based interface
st.markdown("""
<style>
    .reportview-container { background: #f5f7f8; }
    .stButton>button { width: 100%; background-color: #4A90E2; color: white; border-radius: 8px; border: none; font-weight: bold; }
    .stButton>button:hover { background-color: #357ABD; color: white; }
    .weather-card { padding: 20px; border-radius: 12px; background-color: #ffffff; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px; border-left: 5px solid #4A90E2; }
    .outfit-card { padding: 20px; border-radius: 12px; background-color: #ffffff; box-shadow: 0 4px 6px rgba(0,0,0,0.05); border-left: 5px solid #2ECC71; }
    .tip-card { padding: 15px; border-radius: 8px; background-color: #FFF9E6; border-left: 5px solid #F1C40F; margin-top: 10px; font-size: 0.95rem; }
    .outfit-item { font-size: 1.1rem; margin-bottom: 8px; }
</style>
""", unsafe_content_type=True)


# --- Core Functions (Adapted from weather_thing.py) ---

def get_weather_data(city_name, api_key):
    base_url = "http://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city_name,
        "appid": api_key,
        "units": "metric",
        "lang": "zh_tw"
    }
    response = requests.get(base_url, params=params)
    if response.status_code != 200:
        raise Exception("找不到該城市，請檢查拼字是否正確。")
    
    data = response.json()
    temperature = data['main']['temp']
    humidity = data['main']['humidity']
    
    # Simple check for rain in description
    rain_status = False
    if 'weather' in data and data['weather']:
        weather_description = data['weather'][0]['description'].lower()
        if any(keyword in weather_description for keyword in ['rain', 'shower', '雨', '霪']):
            rain_status = True

    rain_chance = 70 if rain_status else 10
    return temperature, humidity, rain_chance


def calculate_apparent_temperature(temperature, humidity):
    if temperature >= 25 and humidity > 60:
        return temperature + (humidity * 0.05)
    elif temperature <= 18 and humidity > 70:
        return temperature - (humidity * 0.03)
    return temperature


def get_outfit_recommendation(city, temp, humidity, rain_chance):
    apparent_temp = calculate_apparent_temperature(temp, humidity)

    outfit_database = [
        {"max_temp": 10, "style": "🥶 重度抗寒保暖", "top": "發熱衣 + 厚毛衣/衛衣", "outer": "長版羽絨衣或防風厚大衣", "bottom": "刷毛長褲 / 厚磅牛仔褲", "accessories": ["圍巾", "手套"]},
        {"max_temp": 15, "style": "🧥 冬日經典大衣風", "top": "發熱衣 + 針織衫或襯衫", "outer": "羊毛大衣或防風外套", "bottom": "長褲或厚裙搭配褲襪", "accessories": ["圍巾"]},
        {"max_temp": 20, "style": "🍂 舒適層次洋蔥式", "top": "長袖襯衫、大學T 或薄毛衣", "outer": "西裝外套、牛仔外套或飛行夾克", "bottom": "各類休閒長褲、棉裙", "accessories": []},
        {"max_temp": 25, "style": "🌸 春秋休閒風", "top": "短袖 T-shirt 或薄襯衫", "outer": "隨身攜帶輕薄針織衫或抗 UV 薄外套（應付室內冷氣）", "bottom": "九分褲、寬褲、長裙", "accessories": ["墨鏡"]},
        {"max_temp": 99, "style": "☀️ 清涼消暑排汗", "top": "透氣背心、寬鬆短袖 T-shirt", "outer": "無需外套（或防曬極薄外套）", "bottom": "短褲、涼爽棉麻裙", "accessories": ["遮陽帽", "墨鏡"]}
    ]

    matched_outfit = None
    for outfit in outfit_database:
        if apparent_temp <= outfit["max_temp"]:
            matched_outfit = outfit
            break

    special_tips = []
    if rain_chance >= 70:
        special_tips.append("🚨 降雨機率極高！建議穿著防潑水鞋款（或防水靴），並務必攜帶雨具。")
    elif 30 <= rain_chance < 70:
        special_tips.append("🌦️ 有局部短暫雨機率，出門記得在包包放把折疊傘備用。")

    if (city.lower() in ["taipei", "台北"]) and temp > 28:
        special_tips.append("🏢 台北辦公室與商場冷氣通常較強，進出室內外溫差大，建議準備薄罩衫。")
    elif city.lower() == "london":
        special_tips.append("🇬🇧 倫敦天氣多變且風大，比起雨傘，帶有一頂防風防雨帽的外套更實用。")

    return {
        "city": city,
        "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "temp": temp,
        "humidity": humidity,
        "rain_chance": rain_chance,
        "apparent_temp": f"{apparent_temp:.1f}",
        "style": matched_outfit["style"],
        "outfit": {
            "上裝": matched_outfit["top"],
            "外搭": matched_outfit["outer"],
            "下裝": matched_outfit["bottom"],
            "配件": ", ".join(matched_outfit["accessories"]) if matched_outfit["accessories"] else "無特定"
        },
        "tips": special_tips
    }


# --- UI Layout ---

st.title("🧥 AI 天氣穿搭推薦系統")
st.caption("輸入城市名稱，即時獲取當地下雨機率、體感溫度與穿搭指南。")

# Try finding API key in environment file or Streamlit secrets
API_KEY = os.getenv("OPENWEATHERMAP_API_KEY") or st.secrets.get("OPENWEATHERMAP_API_KEY")

if not API_KEY:
    st.error("🔑 未偵測到 OpenWeatherMap API 金鑰。請在專案目錄下設定 .env 檔案或佈署環境變數。")
else:
    # Form layout for input
    with st.form("weather_form"):
        city_input = st.text_input("📍 請輸入欲查詢的城市 (英文或拼音，如: Taipei, Tokyo, London)", value="Taipei")
        submit_button = st.form_submit_button("獲取 AI 穿搭建議")

    if submit_button:
        with st.spinner("正在為您查詢最新天氣與生成穿搭指南..."):
            try:
                # Fetch and calculate
                temp, humidity, rain_chance = get_weather_data(city_input, API_KEY)
                res = get_outfit_recommendation(city_input, temp, humidity, rain_chance)
                
                # --- Present Results UI ---
                st.success(f"🎉 成功獲取 {res['city']} 的即時穿搭指南！")
                
                # 1. Weather Overview Cards
                st.markdown("### 📊 當前天氣觀測")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("實際溫度", f"{res['temp']} °C")
                with col2:
                    st.metric("AI 體感溫度", f"{res['apparent_temp']} °C")
                with col3:
                    st.metric("預估降雨機率", f"{res['rain_chance']}%")
                
                # 2. Outfit Recommendations
                st.markdown("---")
                st.markdown(f"### 👔 今日穿搭推薦風格： `{res['style']}`")
                
                # Render clean UI layout for the items
                st.markdown(f"""
                <div class="outfit-card">
                    <div class="outfit-item"><b>👚 上裝組合：</b> {res['outfit']['上裝']}</div>
                    <div class="outfit-item"><b>🧥 外套搭配：</b> {res['outfit']['外搭']}</div>
                    <div class="outfit-item"><b>👖 下裝選擇：</b> {res['outfit']['下裝']}</div>
                    <div class="outfit-item"><b>🎒 配件點綴：</b> {res['outfit']['配件']}</div>
                </div>
                """, unsafe_content_type=True)
                
                # 3. Special Smart Tips
                if res['tips']:
                    st.markdown("### 💡 智能生活提醒")
                    for tip in res['tips']:
                        st.markdown(f'<div class="tip-card">{tip}</div>', unsafe_content_type=True)
                
                st.caption(f"數據更新時間：{res['time']}")
                
            except Exception as e:
                st.error(f"❌ 錯誤: {e}")