import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="追 SEVENTEEN，去哪一站最划算？", page_icon="💎", layout="wide")

ITEMS = ["票價", "機票", "住宿", "當地花費"]


@st.cache_data
def load_data():
    return pd.read_csv("follow_tour_data.csv")


base = load_data()

st.title("追 SEVENTEEN，從台北去哪一站最划算？")
st.write(
    "以 2023–24 年 FOLLOW 巡演的 9 座城市為例，把票價、機票、住宿和當地花費加總，"
    "比較同一場演唱會在不同城市的真實追星成本。"
)

with st.sidebar:
    st.header("你的追星條件")
    tier = st.radio("票種", ["最低價票", "VIP／最高價票"])
    nights = st.slider("住宿晚數", 1, 6, 2)
    daily = st.slider("每天餐飲與交通（新台幣）", 500, 4000, 1500, 100)

st.caption(
    "機票條件：台北出發來回、廉航、不含託運行李，出發 2027/3/19、回程 2027/3/21，"
    "於出發前約三個月自行查詢。住宿：評分 7 分以上、距市中心最近的前 10 間"
    "（已刪除部分過貴者）的兩晚房價中位數，換算成每晚；以獨旅單人價位計算；匯率採臺灣銀行 2026/12/14 牌告現金賣出價。"
)
with st.expander("調整假設：匯率、機票、住宿（可自行修改）"):
    edited = st.data_editor(
        base[["city", "fx_to_twd", "flight_twd", "hotel_per_night_twd"]],
        hide_index=True,
        disabled=["city"],
        column_config={
            "city": "城市",
            "fx_to_twd": "匯率（當地幣→台幣）",
            "flight_twd": "台北來回機票（台幣）",
            "hotel_per_night_twd": "每晚住宿（台幣）",
        },
    )

df = base.drop(columns=["fx_to_twd", "flight_twd", "hotel_per_night_twd"]).merge(edited, on="city")
price_col = "low_price" if tier == "最低價票" else "high_price"
df["票價"] = df[price_col] * df["fx_to_twd"]
df["機票"] = df["flight_twd"]
df["住宿"] = df["hotel_per_night_twd"] * nights
df["當地花費"] = daily * (nights + 1)
df["總花費"] = df[ITEMS].sum(axis=1)
df["票價占比"] = df["票價"] / df["總花費"]
df = df.sort_values("總花費").reset_index(drop=True)

cheapest, priciest = df.iloc[0], df.iloc[-1]
cheapest_ticket = df.loc[df["票價"].idxmin()]

c1, c2, c3 = st.columns(3)
c1.metric("總花費最低", cheapest["city"], f"NT${cheapest['總花費']:,.0f}", delta_color="off")
c2.metric("總花費最高", priciest["city"], f"NT${priciest['總花費']:,.0f}", delta_color="off")
c3.metric("票價占總花費", f"{df['票價占比'].min():.0%} – {df['票價占比'].max():.0%}")

if cheapest_ticket["city"] != cheapest["city"]:
    st.info(
        f"票價最便宜的是 {cheapest_ticket['city']}，但加上機票和住宿後，"
        f"總花費最低的是 {cheapest['city']}。看票價選城市，不一定最省錢。"
    )
st.write(
    f"最貴與最便宜的城市差 **NT${priciest['總花費'] - cheapest['總花費']:,.0f}**，"
    f"其中票價最多只佔 {df['票價占比'].max():.0%}，其餘多是機票、住宿和當地花費。"
)

long = df.melt(id_vars="city", value_vars=ITEMS, var_name="item", value_name="amount")
chart = (
    alt.Chart(long)
    .mark_bar()
    .encode(
        y=alt.Y("city:N", sort=list(df["city"]), title=None),
        x=alt.X("amount:Q", title="新台幣"),
        color=alt.Color(
            "item:N",
            sort=ITEMS,
            title="項目",
            scale=alt.Scale(domain=ITEMS, range=["#3E5C93", "#92A8D1", "#F2A7A9", "#D9C3C2"]),
        ),
        tooltip=["city", "item", alt.Tooltip("amount:Q", format=",.0f")],
    )
    .properties(height=380)
)
st.altair_chart(chart, width="stretch")

st.subheader("各站資料與可信度")
show = df[["city", "venue", "dates", "currency", price_col, "總花費", "source", "confidence", "note"]].copy()
show["總花費"] = show["總花費"].round(0).astype(int)
show.columns = ["城市", "場館", "日期", "幣別", "當地票價", "總花費（台幣）", "票價來源", "可信度", "備註"]
st.dataframe(show, hide_index=True)

st.caption(
    "資料限制：票價來自官方公告與媒體報導，部分城市只有價格範圍或為第三方整理，"
    "可信度欄位已標示；機票、住宿與匯率皆為查詢當下的價格；匯率會變動，演出當時的實際花費可能不同，不是實際報價。"
)
