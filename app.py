import streamlit as st
import pandas as pd
import plotly.express as px
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import tempfile
import numpy as np

# -------------------------------------------------------
# Page Config
# -------------------------------------------------------
st.set_page_config(
    page_title="Crime Data Inquiry Master",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🚨 Crime Data Inquiry & Display Master")
st.markdown("---")
st.write("Upload a CSV file containing crime records to explore, filter, and visualize data.")

# -------------------------------------------------------
# Cached Data Loader
# -------------------------------------------------------
@st.cache_data
def load_data(file):
    return pd.read_csv(file, low_memory=False)

# -------------------------------------------------------
# Visualization Generator
# -------------------------------------------------------
@st.cache_data
def generate_visual_data(df):
    return df.copy()

def generate_report_visuals(df, title_prefix="Filtered Data"):

    st.subheader(f"📊 Visual Representations for {title_prefix}")

    required_cols = ['State', 'City', 'Crime_Type', 'Date', 'Victims', 'Status']

    for col in required_cols:
        if col not in df.columns:
            st.warning(f"Required column '{col}' missing. Some visuals skipped.")
            return

    df = df.copy()

    # Ensure Date conversion safely
    if 'Date' in df.columns:
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')

    # ---------------------------
    # BASIC DISTRIBUTIONS
    # ---------------------------

    col1, col2 = st.columns(2)

    with col1:
        crime_counts = df['Crime_Type'].value_counts().reset_index()
        crime_counts.columns = ['Crime_Type', 'Count']
        fig1 = px.bar(crime_counts.head(10),
                      x='Crime_Type',
                      y='Count',
                      title="Top 10 Crime Types",
                      color='Count')
        st.plotly_chart(fig1, use_container_width=True)

    with col2:
        status_counts = df['Status'].value_counts().reset_index()
        status_counts.columns = ['Status', 'Count']
        fig2 = px.pie(status_counts,
                      names='Status',
                      values='Count',
                      title="Case Status Distribution")
        st.plotly_chart(fig2, use_container_width=True)

    # ---------------------------
    # STATE & CITY ANALYSIS
    # ---------------------------

    col3, col4 = st.columns(2)

    with col3:
        state_counts = df['State'].value_counts().head(10)
        fig3 = px.bar(state_counts,
                      title="Top 10 States by Crime Volume")
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        city_counts = df['City'].value_counts().head(10)
        fig4 = px.bar(city_counts,
                      title="Top 10 Cities by Crime Volume")
        st.plotly_chart(fig4, use_container_width=True)

    # ---------------------------
    # TEMPORAL ANALYSIS
    # ---------------------------

    df_valid_dates = df.dropna(subset=['Date'])

    if not df_valid_dates.empty:

        df_monthly = df_valid_dates.groupby(
            df_valid_dates['Date'].dt.to_period('M')
        ).size().reset_index(name='Count')

        df_monthly['Date'] = df_monthly['Date'].dt.to_timestamp()

        fig5 = px.line(df_monthly,
                       x='Date',
                       y='Count',
                       title="Monthly Crime Trend")

        st.plotly_chart(fig5, use_container_width=True)

    # ---------------------------
    # VICTIM ANALYSIS
    # ---------------------------

    if 'Victims' in df.columns:
        fig6 = px.histogram(df[df['Victims'] > 0],
                            x='Victims',
                            title="Victim Distribution",
                            nbins=40)
        st.plotly_chart(fig6, use_container_width=True)

    # ---------------------------
    # DATA TABLE SUMMARY
    # ---------------------------

    st.markdown("### 📋 Statistical Summary")
    st.dataframe(df.describe(include='all'))

    st.success("✅ Visual analytics generated successfully!")
    st.markdown("---")


# -------------------------------------------------------
# MAIN APPLICATION
# -------------------------------------------------------

uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

if uploaded_file:

    df = load_data(uploaded_file)

    st.write("### 📊 Dataset Preview")
    st.dataframe(df.head())

    # Sidebar Filters
    st.sidebar.header("🔎 Filter Data")

    filtered_df = df.copy()

    if 'State' in df.columns:
        states = st.sidebar.multiselect(
            "Select State(s)",
            df['State'].dropna().unique(),
            default=df['State'].dropna().unique()
        )
        filtered_df = filtered_df[filtered_df['State'].isin(states)]

    if 'City' in df.columns:
        cities = st.sidebar.multiselect(
            "Select City(s)",
            df['City'].dropna().unique(),
            default=df['City'].dropna().unique()
        )
        filtered_df = filtered_df[filtered_df['City'].isin(cities)]

    if 'Crime_Type' in df.columns:
        crimes = st.sidebar.multiselect(
            "Select Crime Type(s)",
            df['Crime_Type'].dropna().unique(),
            default=df['Crime_Type'].dropna().unique()
        )
        filtered_df = filtered_df[filtered_df['Crime_Type'].isin(crimes)]

    st.write("### 🔎 Filtered Data Preview")
    st.dataframe(filtered_df.head(20))
    st.info(f"Total Records: {len(filtered_df)}")

    if not filtered_df.empty:
        generate_report_visuals(filtered_df)
    else:
        st.warning("No data available for selected filters.")

    # CSV Download
    csv = filtered_df.to_csv(index=False).encode('utf-8')
    st.download_button(
        "📥 Download Filtered Data (CSV)",
        csv,
        "filtered_crime_data.csv",
        "text/csv"
    )

    # Simple PDF Report
    if st.button("📄 Generate PDF Report (Text Only)"):
        temp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        c = canvas.Canvas(temp.name, pagesize=letter)

        c.setFont("Helvetica-Bold", 14)
        c.drawString(30, 750, "Crime Data Inquiry Report")

        c.setFont("Helvetica", 12)
        c.drawString(30, 730, f"Total Records: {len(filtered_df)}")

        y = 700
        for _, row in filtered_df.head(30).iterrows():
            line = ", ".join([str(v) for v in row.values])
            if y < 50:
                c.showPage()
                y = 750
            c.drawString(30, y, line)
            y -= 15

        c.save()

        with open(temp.name, "rb") as f:
            st.download_button(
                "Download PDF Report",
                f,
                file_name="crime_inquiry_report.pdf",
                mime="application/pdf"
            )

        temp.close()
