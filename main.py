import json

import pandas as pd
import requests
import streamlit as st
import plotly.graph_objects as go

st.set_page_config(page_title="전국 고령화 단계구분도", layout="wide")

POP_URL = "https://raw.githubusercontent.com/greatsong/modudata/main/data/population_yearly.csv.gz"
GEO_URL = "https://raw.githubusercontent.com/greatsong/modudata/main/data/boundaries/sigungu_kr.geojson"
YEAR = 2026


@st.cache_data(show_spinner="인구 데이터를 불러오는 중...")
def load_population():
    df = pd.read_csv(POP_URL, compression="gzip")
    df = df[df["연도"] == YEAR].copy()
    df["코드"] = df["코드"].astype(str).str.zfill(10)
    df["시군구코드"] = df["코드"].str[:5]

    total_cols = [c for c in df.columns if c.startswith("계_")]
    old_cols = [
        c for c in total_cols
        if c == "계_100세 이상" or (c.startswith("계_") and c.endswith("세") and int(c[2:-1]) >= 65)
    ]

    df["전체인구"] = df[total_cols].sum(axis=1)
    df["고령인구"] = df[old_cols].sum(axis=1)

    agg = df.groupby("시군구코드", as_index=False)[["전체인구", "고령인구"]].sum()
    agg["고령화율"] = (agg["고령인구"] / agg["전체인구"] * 100).round(2)
    return agg


@st.cache_data(show_spinner="시군구 경계 데이터를 불러오는 중...")
def load_geojson():
    r = requests.get(GEO_URL)
    r.raise_for_status()
    return r.json()


agg = load_population()
geojson = load_geojson()

# geojson 속성의 코드도 문자열/5자리로 통일
for feat in geojson["features"]:
    feat["properties"]["코드"] = str(feat["properties"]["코드"]).zfill(5)

geo_codes = {feat["properties"]["코드"] for feat in geojson["features"]}
name_map = {feat["properties"]["코드"]: feat["properties"]["시군구"] for feat in geojson["features"]}

agg = agg[agg["시군구코드"].isin(geo_codes)].copy()
agg["시군구명"] = agg["시군구코드"].map(name_map)

st.title("전국 고령화 단계구분도")
st.caption(f"{YEAR}년 6월 기준, 시군구별 65세 이상 인구 비율")

fig = go.Figure(
    go.Choropleth(
        geojson=geojson,
        featureidkey="properties.코드",
        locations=agg["시군구코드"],
        z=agg["고령화율"],
        customdata=agg["시군구명"],
        colorscale="Reds",
        colorbar_title="고령화율(%)",
        hovertemplate="%{customdata}<br>고령화율: %{z:.2f}%<extra></extra>",
        marker_line_color="white",
        marker_line_width=0.5,
    )
)

fig.update_geos(
    visible=False,
    fitbounds="locations",
    bgcolor="rgba(0,0,0,0)",
)

fig.update_layout(
    margin=dict(l=0, r=0, t=0, b=0),
    height=800,
)

st.plotly_chart(fig, use_container_width=True)

with st.expander("데이터 표 보기"):
    st.dataframe(
        agg[["시군구코드", "시군구명", "전체인구", "고령인구", "고령화율"]]
        .sort_values("고령화율", ascending=False)
        .reset_index(drop=True)
    )
