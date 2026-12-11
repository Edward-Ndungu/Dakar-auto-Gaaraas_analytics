import sqlite3
import base64
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
import streamlit.components.v1 as components

from scraper_selenium import scrape_dakar_auto, scrape_gaaraas

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CLEAN_DIR = DATA_DIR / "cleaned" if (DATA_DIR / "cleaned").exists() else DATA_DIR / "cleand"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = BASE_DIR / "vehicles.db"

SUBMISSION_FORM_URL = (
    "https://docs.google.com/forms/d/e/1FAIpQLSd4STAPEh_3hPm95D_SDd7Mzd-gcFI-8cfy1sT9YfljyZpsTA/viewform?usp=header"
)

CSV_FILES = {
    "dakar_clean": CLEAN_DIR / "dakar_auto_clean.csv",
    "gaaraas_clean": CLEAN_DIR / "gaaraas_clean.csv",
    "dakar_raw": RAW_DIR / "dakar-auto_raw.csv",
    "gaaraas_raw": RAW_DIR / "gaaraas-com_raw.csv",
}

st.set_page_config(
    page_title="DATA COLLECTION PROJECT — Dakar-Auto & Gaaraas",
    page_icon="🚗",
    layout="wide",
)


def get_connection():
    return sqlite3.connect(str(DB_PATH), check_same_thread=False)


def init_db_from_csvs():
    conn = get_connection()
    with conn:
        for table_name, file_path in CSV_FILES.items():
            if file_path.exists():
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table_name,),
                )
                if cursor.fetchone() is None:
                    df = pd.read_csv(file_path)
                    df.to_sql(table_name, conn, if_exists="replace", index=False)
    conn.close()


def save_to_sql(df: pd.DataFrame, table_name: str, mode: str = "append"):
    conn = get_connection()
    with conn:
        df.to_sql(table_name, conn, if_exists=mode, index=False)
    conn.close()


def load_table(table_name: str, fallback_csv: Path | None = None) -> pd.DataFrame:
    conn = get_connection()
    try:
        df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    except Exception:
        df = pd.DataFrame()
    conn.close()

    if df.empty and fallback_csv and fallback_csv.exists():
        df = pd.read_csv(fallback_csv)
    return df


def standardize_combined(dakar_df: pd.DataFrame, gaaraas_df: pd.DataFrame) -> pd.DataFrame:
    frames = []
    if not dakar_df.empty:
        d1 = dakar_df.copy()
        d1["source"] = "Dakar-Auto"
        d1 = d1.rename(columns={"fuel-type": "fuel_type"})
        frames.append(d1)

    if not gaaraas_df.empty:
        d2 = gaaraas_df.copy()
        d2["source"] = "Gaaraas"
        d2 = d2.rename(
            columns={
                "zbrand": "brand",
                "gearbox-type": "transmission",
                "region-of-sale": "region",
            }
        )
        if "brand" in d2.columns:
            d2["brand"] = d2["brand"].astype(str).str.replace("\u2011", "-", regex=False)
        frames.append(d2)

    if not frames:
        return pd.DataFrame()

    combined = pd.concat(frames, ignore_index=True)
    for col in ["year", "price", "mileage"]:
        if col in combined.columns:
            combined[col] = pd.to_numeric(combined[col], errors="coerce")
    if "brand" in combined.columns:
        combined["brand"] = combined["brand"].astype(str).str.strip().str.title()
    return combined


init_db_from_csvs()

# ---------------------------------------------------------
# DATA COLLECTION PROJECT SIDEBAR — styled project panel and form links
# ---------------------------------------------------------

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #101d33 0%, #203c59 100%);
    }
    [data-testid="stSidebar"] * {
        color: #f4f7fb;
    }
    [data-testid="stSidebar"] input {
        color: #172033 !important;
        background: #ffffff !important;
    }
    .sidebar-brand {
        background: linear-gradient(135deg, #213e60, #315d82);
        border: 1px solid rgba(255,255,255,0.16);
        border-radius: 15px;
        padding: 18px 15px;
        margin: 4px 0 18px 0;
    }
    .sidebar-brand h2 {
        color: #ffffff !important;
        font-size: 23px !important;
        margin: 5px 0 !important;
    }
    .sidebar-brand p {
        color: #dce8f4 !important;
        font-size: 12px !important;
        line-height: 1.5;
        margin: 0 !important;
    }
    .sidebar-section {
        color: #e2b85b !important;
        font-size: 11px !important;
        font-weight: 700;
        letter-spacing: 1px;
        margin: 16px 0 8px 0;
    }
    .sidebar-note {
        background: rgba(255,255,255,0.08);
        border-left: 3px solid #e2b85b;
        border-radius: 7px;
        padding: 11px;
        color: #e8f0f8 !important;
        font-size: 12px !important;
        line-height: 1.5;
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div style="font-size:28px;">🚘</div>
            <h2>DATA COLLECTION PROJECT</h2>
            <p>Dakar-Auto &amp; Gaaraas<br>
            Vehicle Data Collection &amp; Analytics</p>
        </div>
        <div class="sidebar-section">PROJECT WORKSPACE</div>
        <div class="sidebar-note">
            Explore vehicle listings, compare market prices,
            discover popular brands and understand vehicle
            market patterns.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f"Clean folder: {CLEAN_DIR.name}  •  Raw folder: {RAW_DIR.name}")
    st.divider()
    st.markdown(
        '<div class="sidebar-section">EVALUATION FORMS</div>',
        unsafe_allow_html=True,
    )
    google_eval_url = st.text_input(
        "Google Evaluation Form Link",
        value="https://docs.google.com/forms/d/e/1FAIpQLSeAF8qCXRzKZHKuBJDz3iiB9lfq95NY7S4d3s6B6OcPss4sBA/viewform?usp=dialog",
        placeholder="Paste your Google Forms link here",
    )
    kobo_eval_url = st.text_input(
        "KoboToolbox Evaluation Form Link",
        value="https://ee.kobotoolbox.org/x/TLpQfq4i",
        placeholder="Paste your KoboToolbox link here",
    )
    st.divider()
    st.markdown(
        '<div class="sidebar-section">ABOUT THIS DASHBOARD</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        "A vehicle data collection and analytics application combining "
        "Selenium scraping, Web Scraper datasets, data exploration and SQL."
    )


# ---------------------------------------------------------
# VISUAL HEADER — uses the exact selected local car banner
# Save the image as: DC_PROJECT/images/car_banner.jpg
# ---------------------------------------------------------

BANNER_PATH = BASE_DIR / "images" / "car_banner.jpg"


def show_section_banner(image_name: str, section_name: str):
    """Display a section-specific background banner from the local images folder."""
    image_path = BASE_DIR / "images" / image_name
    if image_path.exists():
        with open(image_path, "rb") as image_file:
            image_data = base64.b64encode(image_file.read()).decode("utf-8")
        # Each tab gets its own CSS class. Streamlit executes all tab blocks,
        # so a shared class name would let the last banner override the others.
        section_class = "section_visual_" + image_name.replace(".", "_").replace("-", "_")
        st.markdown(
            f"""
            <style>
            .{section_class} {{
                background:
                    linear-gradient(90deg, rgba(5, 16, 32, 0.18), rgba(5, 16, 32, 0.08)),
                    url("data:image/jpeg;base64,{image_data}");
                background-size: contain;
                background-repeat: ro-repeat;
                background-position: center;
                height: 280px;
                min-height: 280x;
                border-radius: 14px;
                margin: 0 0 20px 0;
                box-shadow: 0 7px 20px rgba(0,0,0,0.16);
            }}
            </style>
            <div class="{section_class}" role="img" aria-label="{section_name} section banner"></div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info(f"Add images/{image_name} to display the {section_name} banner.")


if BANNER_PATH.exists():
    with open(BANNER_PATH, "rb") as banner_file:
        banner_data = base64.b64encode(banner_file.read()).decode("utf-8")

    st.markdown(
        f"""
        <style>
        .vehicle-hero {{
            background:
                linear-gradient(90deg, rgba(5, 16, 32, 0.84), rgba(5, 16, 32, 0.22)),
                url("data:image/jpeg;base64,{banner_data}");
            background-size: cover;
            background-position: center 55%;
            min-height: 235px;
            border-radius: 16px;
            padding: 38px 34px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            margin: 4px 0 22px 0;
            box-shadow: 0 8px 24px rgba(0,0,0,0.18);
        }}
        .vehicle-hero h1 {{
            color: #ffffff !important;
            font-size: 2.15rem !important;
            line-height: 1.15 !important;
            margin: 0 0 10px 0 !important;
            font-weight: 750 !important;
        }}
        .vehicle-hero p {{
            color: rgba(255,255,255,0.95) !important;
            font-size: 1rem !important;
            margin: 0 !important;
        }}
        </style>
        <div class="vehicle-hero">
            <h1>Dakar-Auto &amp; Gaaraas</h1>
            <p>Vehicle Data Collection, Market Insights &amp; Analytics</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        """
        <style>
        .vehicle-hero-fallback {
            background: linear-gradient(115deg, #101d33, #315d82);
            border-radius: 16px;
            padding: 36px;
            margin: 4px 0 22px 0;
        }
        .vehicle-hero-fallback h1 {
            color: white !important;
            font-size: 2.1rem !important;
            margin: 0 0 8px 0 !important;
        }
        .vehicle-hero-fallback p {
            color: #e7eef7 !important;
            margin: 0 !important;
        }
        </style>
        <div class="vehicle-hero-fallback">
            <h1>Dakar-Auto &amp; Gaaraas</h1>
            <p>Vehicle Data Collection, Market Insights &amp; Analytics</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Add your selected car photo at images/car_banner.jpg to display it here.")

tab_dash, tab_scraper, tab_raw, tab_sql, tab_eval = st.tabs(
    [
        "📊 Cleaned Data Dashboard",
        "🕷️ Selenium Scraper (Multi-Page)",
        "📥 Raw Web Scraper Data",
        "🗄️ SQL Database Explorer",
        "📝 Evaluation Forms (Kobo & Google)",
    ]
)

with tab_dash:
    show_section_banner("cleaned_bg.jpg", "Cleaned Data Dashboard")
    dakar_clean_df = load_table("dakar_clean", CSV_FILES["dakar_clean"])
    gaaraas_clean_df = load_table("gaaraas_clean", CSV_FILES["gaaraas_clean"])
    combined = standardize_combined(dakar_clean_df, gaaraas_clean_df)

    if combined.empty:
        st.warning("No cleaned CSVs found in `data/cleaned` (or `data/cleand`).")
    else:
        f_col1, f_col2, f_col3 = st.columns(3)
        selected_sources = f_col1.multiselect(
            "Source",
            options=sorted(combined["source"].dropna().unique()),
            default=sorted(combined["source"].dropna().unique()),
        )
        brand_opts = sorted(combined["brand"].dropna().unique())
        selected_brands = f_col2.multiselect("Brand (V1)", options=brand_opts, default=[])

        valid_prices = combined["price"].dropna()
        max_p = int(valid_prices.quantile(0.99)) if not valid_prices.empty else 50_000_000
        price_cap = f_col3.number_input("Price Cap (FCFA, 0 = all)", min_value=0, value=max(max_p, 10_000_000), step=1_000_000)

        view_df = combined[combined["source"].isin(selected_sources)].copy()
        if selected_brands:
            view_df = view_df[view_df["brand"].isin(selected_brands)]
        if price_cap > 0 and "price" in view_df.columns:
            view_df = view_df[(view_df["price"] <= price_cap) | (view_df["price"].isna())]

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Listings Shown", f"{len(view_df):,}")
        m2.metric("Median Price", f"{view_df['price'].median():,.0f} FCFA" if view_df["price"].notna().any() else "N/A")
        m3.metric("Median Mileage", f"{view_df['mileage'].median():,.0f} km" if view_df["mileage"].notna().any() else "N/A")
        m4.metric("Unique Brands", f"{view_df['brand'].nunique():,}")

        c1, c2 = st.columns(2)
        with c1:
            top_b = view_df["brand"].value_counts().head(12).reset_index()
            top_b.columns = ["Brand", "Count"]
            fig_b = px.bar(top_b, x="Count", y="Brand", orientation="h", title="Top 12 Brands")
            fig_b.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig_b, use_container_width=True)

        with c2:
            p_df = view_df.dropna(subset=["price", "source"])
            p_df = p_df[p_df["price"] > 50_000]
            fig_p = px.box(p_df, x="source", y="price", color="source", title="Price Distribution by Source")
            st.plotly_chart(fig_p, use_container_width=True)

        if {"source", "brand", "model", "price"}.issubset(view_df.columns):
            tree_df = (
                view_df.dropna(subset=["brand", "model", "price"])
                .groupby(["source", "brand", "model"], as_index=False)
                .agg(listings=("price", "count"), median_price=("price", "median"))
                .sort_values("listings", ascending=False)
                .head(100)
            )
            if not tree_df.empty:
                fig_t = px.treemap(
                    tree_df,
                    path=["source", "brand", "model"],
                    values="listings",
                    color="median_price",
                    title="Hierarchy View: Source → Brand → Model (Top 100 Branches)",
                )
                st.plotly_chart(fig_t, use_container_width=True)

        st.dataframe(view_df.head(500), use_container_width=True)

with tab_scraper:
    show_section_banner("selenium_bg.jpg", "Selenium Scraper")
    st.subheader("Live Multi-Page Scraper (Selenium Only)")
    s_col1, s_col2, s_col3 = st.columns(3)
    target_site = s_col1.selectbox("Target Source", ["Dakar-Auto", "Gaaraas"])
    start_page = s_col2.number_input("Start Page", min_value=1, max_value=200, value=1)
    end_page = s_col3.number_input(
        "End Page",
        min_value=1,
        max_value=200 if target_site == "Dakar-Auto" else 100,
        value=2,
    )
    headless = st.checkbox("Run Headless Chrome", value=True)
    save_sql_opt = st.checkbox("Save scraped & cleaned rows to SQLite database", value=True)

    if st.button("🚀 Start Scraping", type="primary"):
        if end_page < start_page:
            st.error("End Page must be greater than or equal to Start Page.")
        else:
            progress = st.progress(0, text="Initializing Selenium WebDriver...")
            try:
                if target_site == "Dakar-Auto":
                    scraped_df = scrape_dakar_auto(
                        start_page=int(start_page),
                        end_page=int(end_page),
                        headless=headless,
                        progress_callback=lambda pct, msg: progress.progress(pct, text=msg),
                    )
                    table_target = "dakar_clean"
                else:
                    scraped_df = scrape_gaaraas(
                        start_page=int(start_page),
                        end_page=int(end_page),
                        headless=headless,
                        progress_callback=lambda pct, msg: progress.progress(pct, text=msg),
                    )
                    table_target = "gaaraas_clean"

                progress.progress(1.0, text="Scraping complete.")
                st.success(f"Scraped & cleaned {len(scraped_df)} rows from {target_site}.")
                st.dataframe(scraped_df, use_container_width=True)

                if save_sql_opt and not scraped_df.empty:
                    save_to_sql(scraped_df, table_target, mode="append")
                    st.info(f"Appended {len(scraped_df)} rows to SQLite table `{table_target}`.")
            except Exception as exc:
                st.error(f"Scraping error: {exc}")
                

with tab_raw:
    show_section_banner("raw_data_bg.jpg", "Raw Web Scraper Data")
    st.subheader("Raw Uncleaned Data (No-Code Web Scraper)")
    raw_choice = st.radio(
        "Choose Raw Dataset",
        ["Dakar-Auto Raw (dakar-auto_raw.csv)", "Gaaraas Raw (gaaraas-com_raw.csv)"],
        horizontal=True,
    )

    if raw_choice.startswith("Dakar-Auto"):
        raw_df = load_table("dakar_raw", CSV_FILES["dakar_raw"])
        dl_name = "dakar-auto_raw.csv"
    else:
        raw_df = load_table("gaaraas_raw", CSV_FILES["gaaraas_raw"])
        dl_name = "gaaraas-com_raw.csv"

    if raw_df.empty:
        st.warning("Raw CSV file not found in `data/raw`.")
    else:
        st.write(f"**Rows:** {len(raw_df):,} | **Columns:** {len(raw_df.columns)}")
        st.download_button(
            label=f"⬇️ Download {dl_name}",
            data=raw_df.to_csv(index=False).encode("utf-8"),
            file_name=dl_name,
            mime="text/csv",
        )
        st.dataframe(raw_df.head(300), use_container_width=True)

with tab_sql:
    show_section_banner("sql_bg.jpg", "SQL Database Explorer")
    st.subheader("SQLite Database (`vehicles.db`)")
    conn = get_connection()
    tables = pd.read_sql_query(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name", conn
    )["name"].tolist()
    conn.close()

    if not tables:
        st.info("No tables in SQLite database yet.")
    else:
        selected_table = st.selectbox("Select Table", tables)
        default_sql = f"SELECT * FROM {selected_table} LIMIT 200;"
        sql_query = st.text_area("SQL Query", value=default_sql, height=90)

        if st.button("Run SQL Query"):
            try:
                conn = get_connection()
                res_df = pd.read_sql_query(sql_query, conn)
                conn.close()
                st.write(f"Returned **{len(res_df):,}** rows")
                st.dataframe(res_df, use_container_width=True)
            except Exception as e:
                st.error(f"SQL Error: {e}")

with tab_eval:
    show_section_banner("evaluation_bg.jpg", "Evaluation Forms")
    st.subheader("Application Evaluation Forms (KoboToolbox & Google Forms)")
    col_g, col_k = st.columns(2)

    with col_g:
        st.markdown("### Google Form")
        if google_eval_url.startswith("http"):
            st.link_button("Open Google Evaluation Form", google_eval_url, use_container_width=True)
            embed_url = (
                google_eval_url
                if "embedded=true" in google_eval_url
                else f"{google_eval_url}{'&' if '?' in google_eval_url else '?'}embedded=true"
            )
            components.iframe(embed_url, height=600, scrolling=True)
        else:
            st.info("Paste your Google Evaluation Form URL in the sidebar to display and embed it.")

    with col_k:
        st.markdown("### KoboToolbox Form")
        if kobo_eval_url.startswith("http"):
            st.link_button("Open Kobo Evaluation Form", kobo_eval_url, use_container_width=True)
            components.iframe(kobo_eval_url, height=600, scrolling=True)
        else:
            st.info("Paste your KoboToolbox Evaluation Form URL in the sidebar to display and embed it.")

