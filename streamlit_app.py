#######################
# Import libraries
import streamlit as st
import pandas as pd
import altair as alt
import plotly.express as px

#######################
# Page configuration
st.set_page_config(
    page_title="교통사고 다발지역 Dashboard",
    page_icon="🛣️",
    layout="wide",
    initial_sidebar_state="expanded"
)

alt.themes.enable("default")

#######################
# CSS styling
st.markdown("""
<style>
/* 전체 컨테이너 패딩 */
[data-testid="block-container"] {
    padding-left: 2rem;
    padding-right: 2rem;
    padding-top: 1rem;
    padding-bottom: 0rem;
    margin-bottom: -7rem;
}

/* 블록 기본 패딩 제거 */
[data-testid="stVerticalBlock"] {
    padding-left: 0rem;
    padding-right: 0rem;
}

/* ====== 메트릭 카드(Col1 요약지표) 스타일 ====== */
[data-testid="stMetric"] {
    background-color: #ffffff;              /* 흰색 배경 */
    border: 1px solid #e5e7eb;              /* 옅은 회색 경계선 */
    border-radius: 14px;
    text-align: center;
    padding: 16px 0;
    box-shadow: 0 1px 2px rgba(0,0,0,0.04); /* 미세한 그림자 */
}

/* 메트릭 라벨 정렬 */
[data-testid="stMetricLabel"] {
  display: flex;
  justify-content: center;
  align-items: center;
}

/* 델타 아이콘 위치(사용시) */
[data-testid="stMetricDeltaIcon-Up"],
[data-testid="stMetricDeltaIcon-Down"] {
    position: relative;
    left: 38%;
    transform: translateX(-50%);
}
</style>
""", unsafe_allow_html=True)

#######################
# Load data
DATA_PATH = "전국교통사고다발지역표준데이터.csv"   # 업로드한 파일명
df_raw = pd.read_csv(DATA_PATH, encoding="cp949")

#######################
# Helpers
def apply_filters(df, year, types, regions, keyword):
    out = df.copy()
    if year != '전체' and '사고연도' in out.columns:
        out = out[pd.to_numeric(out['사고연도'], errors='coerce').astype('Int64') == int(year)]
    if types and '사고유형구분' in out.columns:
        out = out[out['사고유형구분'].isin(types)]
    if regions and '사고다발지역시도시군구' in out.columns:
        out = out[out['사고다발지역시도시군구'].isin(regions)]
    if keyword and '사고지역위치명' in out.columns:
        out = out[out['사고지역위치명'].astype(str).str.contains(keyword, case=False, na=False)]
    return out

def default_filters(df):
    years = sorted(pd.to_numeric(df['사고연도'], errors='coerce').dropna().astype(int).unique().tolist()) if '사고연도' in df.columns else []
    types = sorted(df['사고유형구분'].dropna().unique().tolist()) if '사고유형구분' in df.columns else []
    regions = sorted(df['사고다발지역시도시군구'].dropna().unique().tolist()) if '사고다발지역시도시군구' in df.columns else []
    return years, types, regions

#######################
# Init session state
if 'show_filters' not in st.session_state:
    st.session_state.show_filters = False

# 기본 필터 상태(전국, 전유형, 전체연도)
years_all, types_all, regions_all = default_filters(df_raw)
if 'filters' not in st.session_state:
    st.session_state.filters = {
        'year': '전체',
        'types': types_all,
        'regions': regions_all,
        'keyword': ''
    }

if 'theme' not in st.session_state:
    st.session_state.theme = "Dark"

#######################
# Sidebar (단순화 버전)
with st.sidebar:
    st.title("교통사고 대시보드")
    # 테마는 사이드바 상단에서 간단 선택
    st.session_state.theme = st.selectbox("차트 테마", ["Dark", "Light"], index=0 if st.session_state.theme=="Dark" else 1)

    # 요약(현재 필터)
    f = st.session_state.filters
    df_preview = apply_filters(df_raw, f['year'], f['types'], f['regions'], f['keyword'])
    st.markdown(f"**선택 결과:** {len(df_preview):,}건")

    # 필터 열기/닫기 버튼
    if not st.session_state.show_filters:
        if st.button("🔎 필터 열기"):
            st.session_state.show_filters = True
    else:
        with st.form("filters_form", clear_on_submit=False):
            st.subheader("필터 설정")
            year_sel = st.selectbox("연도 선택", options=(['전체'] + years_all) if years_all else ['전체'], index=0 if f['year']=='전체' else (['전체'] + years_all).index(f['year']))
            type_sel = st.multiselect("사고 유형", options=types_all, default=f['types'])
            # 전국 토글
            region_all = st.checkbox("전국(모두 포함)", value=(set(f['regions'])==set(regions_all)))
            if region_all:
                region_sel = regions_all
                st.caption(f"전국 선택됨 · 지역 수: {len(regions_all):,}")
            else:
                region_sel = st.multiselect("지역(시·군·구)", options=regions_all, default=f['regions'])
            keyword = st.text_input("키워드(위치명 검색)", value=f['keyword'], placeholder="예: 성정동, 교차로, 학교")

            left, right = st.columns(2)
            apply_clicked = left.form_submit_button("적용")
            reset_clicked = right.form_submit_button("초기화")
        # 폼 바깥의 닫기 버튼
        close_clicked = st.button("⏏️ 필터 닫기")

        if reset_clicked:
            st.session_state.filters = {'year':'전체','types':types_all,'regions':regions_all,'keyword':''}
            st.experimental_rerun()
        if apply_clicked:
            st.session_state.filters = {'year': year_sel, 'types': type_sel, 'regions': region_sel, 'keyword': keyword}
            st.experimental_rerun()
        if close_clicked:
            st.session_state.show_filters = False
            st.experimental_rerun()

#######################
# Compute view df (전국 기본, 필터 반영)
F = st.session_state.filters
df_view = apply_filters(df_raw, F['year'], F['types'], F['regions'], F['keyword'])

#######################
# Dashboard Main Panel
col = st.columns((1.5, 4.5, 2), gap='medium')

# ========= Col[0]: 요약 지표 =========
with col[0]:
    st.subheader("교통사고 요약 지표")

    total_accidents = df_view['사고건수'].sum() if '사고건수' in df_view.columns else 0
    total_casualties = df_view['사상자수'].sum() if '사상자수' in df_view.columns else 0
    total_deaths = df_view['사망자수'].sum() if '사망자수' in df_view.columns else 0
    total_serious = df_view['중상자수'].sum() if '중상자수' in df_view.columns else 0
    total_minor = df_view['경상자수'].sum() if '경상자수' in df_view.columns else 0

    st.metric(label="총 사고건수", value=f"{int(total_accidents):,} 건")
    st.metric(label="총 사상자수", value=f"{int(total_casualties):,} 명")
    st.metric(label="사망자수", value=f"{int(total_deaths):,} 명")
    st.metric(label="중상자수", value=f"{int(total_serious):,} 명")
    st.metric(label="경상자수", value=f"{int(total_minor):,} 명")

    st.markdown("---")

    if '사고유형구분' in df_view.columns:
        type_summary = (
            df_view.groupby('사고유형구분')['사고건수']
            .sum()
            .reset_index()
            .sort_values('사고건수', ascending=False)
        )
        st.markdown("**사고 유형별 비율**")
        fig_type = px.pie(
            type_summary,
            values="사고건수",
            names="사고유형구분",
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Set3
            if st.session_state.theme == "Light"
            else px.colors.sequential.Blues
        )
        st.plotly_chart(fig_type, use_container_width=True)
    else:
        st.info("사고유형구분 데이터가 없습니다.")

# ========= Col[1]: 지도 + 히트맵 =========
with col[1]:
    st.subheader("지도와 연도×지역 히트맵")

    # 지도
    if {'위도', '경도'}.issubset(df_view.columns):
        df_map = df_view.dropna(subset=['위도', '경도']).copy()
        df_map['marker_size'] = df_map['사고건수'].clip(lower=1) if '사고건수' in df_map.columns else 1
        center_lat = float(df_map['위도'].median()) if len(df_map) else 36.5
        center_lon = float(df_map['경도'].median()) if len(df_map) else 127.8

        hover_cols = [c for c in ['사고지역위치명','사고다발지역시도시군구','사고연도','사고건수','사상자수','사망자수','중상자수','경상자수'] if c in df_map.columns]

        fig_map = px.scatter_mapbox(
            df_map, lat='위도', lon='경도',
            size='marker_size',
            color='사고건수' if '사고건수' in df_map.columns else None,
            hover_name='사고지역위치명' if '사고지역위치명' in df_map.columns else None,
            hover_data=hover_cols,
            zoom=5, height=520,
            mapbox_style='open-street-map'
        )
        fig_map.update_layout(margin=dict(l=0, r=0, t=0, b=0), mapbox_center={"lat": center_lat, "lon": center_lon})
        st.plotly_chart(fig_map, use_container_width=True)
    else:
        st.info("지도 표시를 위해 '위도'와 '경도' 컬럼이 필요합니다.")

    st.markdown("---")

    # 히트맵
    need_cols = {'사고연도','사고다발지역시도시군구'}
    if need_cols.issubset(df_view.columns):
        df_h = df_view.copy()
        df_h['사고연도'] = pd.to_numeric(df_h['사고연도'], errors='coerce').astype('Int64')
        if '사고건수' not in df_h.columns: df_h['사고건수'] = 1

        top_n = 15
        top_regions = (
            df_h.groupby('사고다발지역시도시군구')['사고건수']
            .sum().sort_values(ascending=False).head(top_n).index
        )

        heat_df = (
            df_h[df_h['사고다발지역시도시군구'].isin(top_regions)]
            .groupby(['사고연도','사고다발지역시도시군구'], as_index=False)['사고건수']
            .sum()
        )

        years_h = sorted([y for y in heat_df['사고연도'].dropna().unique().tolist()])
        regions_h = top_regions.tolist()
        grid = pd.MultiIndex.from_product([years_h, regions_h], names=['사고연도','사고다발지역시도시군구']).to_frame(index=False)
        heat_df = grid.merge(heat_df, how='left', on=['사고연도','사고다발지역시도시군구']).fillna({'사고건수':0})

        base = alt.Chart(heat_df).encode(
            x=alt.X('사고연도:O', title='연도'),
            y=alt.Y('사고다발지역시도시군구:N', sort=regions_h, title='지역(Top 15)'),
            tooltip=[alt.Tooltip('사고연도:O', title='연도'),
                     alt.Tooltip('사고다발지역시도시군구:N', title='지역'),
                     alt.Tooltip('사고건수:Q', title='사고건수', format=',')]
        )
        heatmap = base.mark_rect().encode(color=alt.Color('사고건수:Q', title='사고건수')).properties(
            width='container', height=max(260, 24*len(regions_h))
        )
        st.altair_chart(heatmap, use_container_width=True)
    else:
        st.info("히트맵 표시를 위해 '사고연도'와 '사고다발지역시도시군구' 컬럼이 필요합니다.")

# ========= Col[2]: Top 리스트 + About =========
with col[2]:
    st.subheader("Top 위험 지역 & About")

    metric_cols = [c for c in ['사고건수','사상자수','사망자수','중상자수','경상자수'] if c in df_view.columns]
    if metric_cols:
        metric_sel = st.selectbox("정렬 지표", metric_cols, index=0)
        group_candidates = [g for g in ['사고다발지역시도시군구','사고지역위치명'] if g in df_view.columns]
        agg_key = st.radio("집계 단위", group_candidates, index=0, horizontal=True)

        topN = st.slider("표시 개수 (Top N)", 5, 30, 10, 1)
        top_df = (
            df_view.groupby(agg_key, as_index=False)[metric_cols]
            .sum().sort_values(metric_sel, ascending=False).head(topN)
        )

        st.markdown(f"**Top {topN} {agg_key} (정렬: {metric_sel})**")
        fig_top = px.bar(
            top_df.sort_values(metric_sel, ascending=True),
            x=metric_sel, y=agg_key, orientation='h', text=metric_sel
        )
        fig_top.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=max(320, 24*len(top_df)))
        fig_top.update_traces(texttemplate='%{text:,}', textposition='outside', cliponaxis=False)
        st.plotly_chart(fig_top, use_container_width=True)

        with st.expander("상세 표 보기", expanded=False):
            st.dataframe(top_df[[agg_key]+metric_cols], use_container_width=True)

        csv = df_view.to_csv(index=False).encode('utf-8-sig')
        st.download_button("현재 필터 결과 CSV 다운로드", data=csv, file_name="교통사고_필터_결과.csv", mime="text/csv")
    else:
        st.info("표시할 지표 컬럼이 없습니다.")

    st.markdown("---")
    st.markdown("### About")
    st.markdown(
        """
- **데이터 출처**: 한국도로교통공단  
- **주요 컬럼**: `사고연도`, `사고유형구분`, `사고다발지역시도시군구`, `사고지역위치명`, `사고건수`, `사상자수`, `사망자수`, `중상자수`, `경상자수`, `위도`, `경도`
        """
    )
