import pandas as pd
import plotly.express as px
import streamlit as st


DATA_FILE = "zomato.csv"


@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE)

    df["City"] = (
        df["Locality"]
        .fillna("")
        .astype(str)
        .str.split(",")
        .str[-1]
        .str.strip()
    )
    df["City"] = df["City"].replace("", pd.NA)

    df["Main_Cuisine"] = (
        df["Category"]
        .fillna("")
        .astype(str)
        .str.split(",")
        .str[0]
        .str.strip()
    )
    df["Main_Cuisine"] = df["Main_Cuisine"].replace("", pd.NA)

    df["Pricing_for_2"] = pd.to_numeric(
        df["Pricing_for_2"], errors="coerce"
    )

    price_order = ["Up to 500", "501-1000", "1001-2000", "Above 2000"]

    def price_band(price):
        if pd.isna(price):
            return pd.NA
        if price <= 500:
            return "Up to 500"
        if price <= 1000:
            return "501-1000"
        if price <= 2000:
            return "1001-2000"
        return "Above 2000"

    df["Price_Band"] = pd.Categorical(
        df["Pricing_for_2"].map(price_band),
        categories=price_order,
        ordered=True,
    )

    df["Dining_Rating"] = pd.to_numeric(
        df["Dining_Rating"], errors="coerce"
    )
    df["Delivery_Rating"] = pd.to_numeric(
        df["Delivery_Rating"], errors="coerce"
    )
    df["Latitude"] = pd.to_numeric(df["Latitude"], errors="coerce")
    df["Longitude"] = pd.to_numeric(df["Longitude"], errors="coerce")

    return df


def kpi_card(label: str, value: str) -> None:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


st.set_page_config(
    page_title="Zomato Delhi NCR Dashboard",
    page_icon=":fork_and_knife:",
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.5rem;}
    [data-testid="stMetric"] {background: #fff; padding: 1rem; border-radius: 12px;}
    .kpi-card {
        background: #ffffff;
        border: 1px solid #eee;
        border-radius: 14px;
        padding: 16px 18px;
        min-height: 112px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.03);
    }
    .kpi-label {color: #7a7a7a; font-size: 0.88rem; margin-bottom: 8px;}
    .kpi-value {color: #222; font-size: 1.7rem; font-weight: 700;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Zomato Delhi NCR Restaurants")
st.caption("Explore restaurant coverage, pricing, cuisines and ratings")

try:
    df = load_data()
except Exception as exc:
    st.error(f"Could not load zomato.csv: {exc}")
    st.stop()

with st.sidebar:
    st.header("Filters")

    cities = ["All"] + sorted(df["City"].dropna().unique().tolist())
    cuisines = ["All"] + sorted(
        df["Main_Cuisine"].dropna().unique().tolist()
    )
    price_bands = ["All"] + [
        "Up to 500",
        "501-1000",
        "1001-2000",
        "Above 2000",
    ]

    selected_city = st.selectbox("City", cities)
    selected_cuisine = st.selectbox("Main cuisine", cuisines)
    selected_price = st.selectbox("Price band", price_bands)

    st.markdown("---")
    st.caption("Missing delivery ratings are excluded from averages.")

filtered = df.copy()

if selected_city != "All":
    filtered = filtered[filtered["City"] == selected_city]
if selected_cuisine != "All":
    filtered = filtered[
        filtered["Main_Cuisine"] == selected_cuisine
    ]
if selected_price != "All":
    filtered = filtered[filtered["Price_Band"] == selected_price]

restaurant_count = len(filtered)
avg_cost = filtered["Pricing_for_2"].mean()
avg_dining = filtered["Dining_Rating"].mean()
avg_delivery = filtered["Delivery_Rating"].mean()

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    kpi_card("Restaurants", f"{restaurant_count:,}")
with kpi2:
    kpi_card(
        "Average Cost for Two",
        f"₹{avg_cost:,.0f}" if pd.notna(avg_cost) else "N/A",
    )
with kpi3:
    kpi_card(
        "Average Dining Rating",
        f"{avg_dining:.2f}" if pd.notna(avg_dining) else "N/A",
    )
with kpi4:
    kpi_card(
        "Average Delivery Rating",
        f"{avg_delivery:.2f}" if pd.notna(avg_delivery) else "N/A",
    )

st.markdown("")

CHART_TEMPLATE = "plotly_white"
CITY_COLOR = "#E23744"

restaurants_by_city = (
    filtered.dropna(subset=["City"])
    .groupby("City", as_index=False)
    .size()
    .rename(columns={"size": "Restaurants"})
    .sort_values("Restaurants", ascending=True)
)

top_cuisines = (
    filtered.dropna(subset=["Main_Cuisine"])
    .groupby("Main_Cuisine", as_index=False)
    .size()
    .rename(columns={"size": "Restaurants"})
    .nlargest(10, "Restaurants")
    .sort_values("Restaurants", ascending=True)
)

top_localities = (
    filtered["Locality"]
    .fillna("")
    .astype(str)
    .str.strip()
    .replace("", pd.NA)
    .dropna()
)
top_localities = (
    top_localities.value_counts()
    .head(10)
    .rename_axis("Locality")
    .reset_index(name="Restaurants")
    .sort_values("Restaurants", ascending=True)
)

restaurants_by_price = (
    filtered.groupby("Price_Band", observed=False)
    .size()
    .rename("Restaurants")
    .reset_index()
)

rating_by_price = (
    filtered.groupby("Price_Band", observed=False)["Dining_Rating"]
    .mean()
    .reset_index(name="Average Dining Rating")
)

row1_left, row1_right = st.columns(2)
with row1_left:
    st.subheader("Restaurants by City")
    if restaurants_by_city.empty:
        st.info("No data matches the selected filters.")
    else:
        fig = px.bar(
            restaurants_by_city,
            x="Restaurants",
            y="City",
            orientation="h",
            text="Restaurants",
            color_discrete_sequence=[CITY_COLOR],
            template=CHART_TEMPLATE,
        )
        fig.update_layout(
            height=420,
            margin=dict(l=20, r=20, t=20, b=20),
            yaxis={"title": ""},
            xaxis={"title": "Restaurants"},
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")

with row1_right:
    st.subheader("Top 10 Cuisines")
    if top_cuisines.empty:
        st.info("No data matches the selected filters.")
    else:
        fig = px.bar(
            top_cuisines,
            x="Restaurants",
            y="Main_Cuisine",
            orientation="h",
            text="Restaurants",
            color_discrete_sequence=["#F5A623"],
            template=CHART_TEMPLATE,
        )
        fig.update_layout(
            height=420,
            margin=dict(l=20, r=20, t=20, b=20),
            yaxis={"title": ""},
            xaxis={"title": "Restaurants"},
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")

row2_left, row2_right = st.columns(2)
with row2_left:
    st.subheader("Top 10 Localities")
    if top_localities.empty:
        st.info("No data matches the selected filters.")
    else:
        fig = px.bar(
            top_localities,
            x="Restaurants",
            y="Locality",
            orientation="h",
            text="Restaurants",
            color_discrete_sequence=["#4C78A8"],
            template=CHART_TEMPLATE,
        )
        fig.update_layout(
            height=420,
            margin=dict(l=20, r=20, t=20, b=20),
            yaxis={"title": ""},
            xaxis={"title": "Restaurants"},
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")

with row2_right:
    st.subheader("Restaurants by Price Band")
    if filtered.empty:
        st.info("No data matches the selected filters.")
    else:
        fig = px.bar(
            restaurants_by_price,
            x="Price_Band",
            y="Restaurants",
            text="Restaurants",
            color_discrete_sequence=["#54A24B"],
            template=CHART_TEMPLATE,
        )
        fig.update_layout(
            height=420,
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis={"title": "Price Band"},
            yaxis={"title": "Restaurants"},
        )
        fig.update_traces(textposition="outside")
        st.plotly_chart(fig, width="stretch")

st.subheader("Average Dining Rating by Price Band")
if filtered.empty:
    st.info("No data matches the selected filters.")
else:
    fig = px.bar(
        rating_by_price,
        x="Price_Band",
        y="Average Dining Rating",
        text="Average Dining Rating",
        color_discrete_sequence=["#9467BD"],
        template=CHART_TEMPLATE,
    )
    fig.update_layout(
        height=400,
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis={"title": "Price Band"},
        yaxis={"title": "Average Dining Rating", "range": [0, 5]},
    )
    fig.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside",
    )
    st.plotly_chart(fig, width="stretch")

st.subheader("Restaurant Locations")
map_data = filtered.dropna(subset=["Latitude", "Longitude"]).copy()
map_data = map_data[
    map_data["Latitude"].between(28, 29.2)
    & map_data["Longitude"].between(76.7, 77.8)
]
hidden_map_count = len(filtered) - len(map_data)

if map_data.empty:
    st.info("No valid latitude and longitude values match the filters.")
else:
    fig = px.scatter_map(
        map_data,
        lat="Latitude",
        lon="Longitude",
        hover_name="Restaurant_Name",
        hover_data={
            "City": True,
            "Main_Cuisine": True,
            "Pricing_for_2": True,
            "Dining_Rating": True,
            "Delivery_Rating": True,
            "Latitude": False,
            "Longitude": False,
        },
        color="Dining_Rating",
        size="Pricing_for_2",
        size_max=14,
        zoom=9,
        color_continuous_scale="Reds",
        map_style="open-street-map",
    )
    fig.update_layout(
        height=560,
        margin=dict(l=0, r=0, t=0, b=0),
        coloraxis_colorbar={"title": "Dining<br>Rating"},
    )
    st.plotly_chart(fig, width="stretch")

if hidden_map_count > 0:
    st.caption(
        f"{hidden_map_count:,} restaurants hidden because of missing or "
        "out-of-range coordinates."
    )
