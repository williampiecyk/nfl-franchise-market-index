import pandas as pd
import streamlit as st
import altair as alt

from finalproject import data, market


st.set_page_config(page_title="NFL Franchise Market Index", layout="wide")

SIGNALS = ["Blue Chip", "Buy", "Hold", "Sell", "Speculative"]
SIGNAL_SCALE = alt.Scale(
    domain=SIGNALS,
    range=["#1f4e9c", "#2a9d5c", "#9aa0a6", "#d1495b", "#e09f3e"],
)
AXIS_SCALE = alt.Scale(domain=[-5, 105])


@st.cache_data(show_spinner=False)
def load_index(refresh: bool, recent_seasons: int) -> pd.DataFrame:
    all_time = data.load_all_time_records(refresh=refresh)
    games = data.load_nflverse_games(refresh=refresh)
    return market.build_market_index(
        all_time,
        games,
        all_time_weight=0.60,
        recent_weight=0.40,
        recent_seasons=recent_seasons,
    )


st.title("NFL Franchise Market Index")

with st.sidebar:
    st.header("Controls")
    recent_seasons = st.slider("Recent momentum window", 3, 10, 5)
    refresh = st.checkbox("Refresh source data")
    signals = st.multiselect(
        "Market signal",
        ["Blue Chip", "Buy", "Hold", "Sell", "Speculative"],
        default=["Blue Chip", "Buy", "Hold", "Sell", "Speculative"],
    )
    market_chart_view = st.radio(
        "Market score chart",
        ["Top 10", "Bottom 10"],
        horizontal=True,
    )

index = load_index(refresh=refresh, recent_seasons=recent_seasons)
filtered = index[index["market_signal"].isin(signals)].copy()
if filtered.empty:
    st.warning("Select at least one market signal in the sidebar.")
    st.stop()

leaders = filtered.head(5)
col1, col2, col3 = st.columns(3)
col1.metric("Top Franchise", leaders.iloc[0]["team"])
col2.metric("Top Market Score", f"{leaders.iloc[0]['market_score']:.1f}")
col3.metric("Biggest Momentum", index.loc[index["momentum"].idxmax(), "team"])

st.subheader("Market Rankings")
display_columns = [
    "team",
    "market_score",
    "all_time_score",
    "recent_score",
    "momentum",
    "market_signal",
    "classification",
    "all_time_win_pct",
    "recent_win_pct",
    "recent_point_diff_per_game",
]
st.dataframe(
    index[display_columns].round(3),
    use_container_width=True,
    hide_index=True,
)

left, right = st.columns(2)

with left:
    st.subheader(f"{market_chart_view} Market Scores")
    if market_chart_view == "Top 10":
        chart_rows = filtered.head(10)
    else:
        chart_rows = filtered.tail(10).sort_values("market_score", ascending=True)
    bars = (
        alt.Chart(chart_rows)
        .mark_bar()
        .encode(
            x=alt.X("market_score:Q", title="Market Score", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("team:N", title=None, sort="-x"),
            color=alt.Color("market_signal:N", title="Market Signal", scale=SIGNAL_SCALE),
            tooltip=[
                alt.Tooltip("team:N", title="Team"),
                alt.Tooltip("market_score:Q", title="Market Score", format=".1f"),
                alt.Tooltip("market_signal:N", title="Signal"),
            ],
        )
    )
    st.altair_chart(bars, use_container_width=True)

with right:
    st.subheader("Legacy vs Recent Momentum")
    points = (
        alt.Chart(filtered)
        .mark_circle(opacity=0.75)
        .encode(
            x=alt.X("all_time_score:Q", title="All-Time Score", scale=AXIS_SCALE),
            y=alt.Y("recent_score:Q", title="Recent Score", scale=AXIS_SCALE),
            color=alt.Color("market_signal:N", title="Market Signal", scale=SIGNAL_SCALE),
            size=alt.Size("market_score:Q", title="Market Score", legend=None),
            tooltip=[
                alt.Tooltip("team:N", title="Team"),
                alt.Tooltip("market_score:Q", title="Market Score", format=".1f"),
                alt.Tooltip("all_time_score:Q", title="All-Time Score", format=".1f"),
                alt.Tooltip("recent_score:Q", title="Recent Score", format=".1f"),
                alt.Tooltip("momentum:Q", title="Momentum", format=".1f"),
                alt.Tooltip("market_signal:N", title="Signal"),
                alt.Tooltip("classification:N", title="Classification"),
            ],
        )
    )
    labels = (
        alt.Chart(filtered)
        .mark_text(align="left", baseline="middle", dx=7, fontSize=10)
        .encode(
            x=alt.X("all_time_score:Q", scale=AXIS_SCALE),
            y=alt.Y("recent_score:Q", scale=AXIS_SCALE),
            text="team_abbr:N",
            color=alt.value("#222222"),
        )
    )
    st.altair_chart(
        (points + labels).interactive(),
        use_container_width=True,
    )

st.subheader("Team Detail")
team = st.selectbox("Choose a franchise", index["team"])
selected = index[index["team"].eq(team)].iloc[0]

detail1, detail2, detail3, detail4 = st.columns(4)
detail1.metric("Market Signal", selected["market_signal"])
detail2.metric("Classification", selected["classification"])
detail3.metric("All-Time Score", f"{selected['all_time_score']:.1f}")
detail4.metric("Recent Score", f"{selected['recent_score']:.1f}", f"{selected['momentum']:.1f}")

st.write(
    f"{team} has an all-time win percentage of "
    f"{selected['all_time_win_pct']:.3f} and a recent win percentage of "
    f"{selected['recent_win_pct']:.3f}. The momentum score compares recent "
    "performance against the franchise's historical baseline."
)
