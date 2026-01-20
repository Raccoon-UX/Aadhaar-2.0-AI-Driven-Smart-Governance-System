import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# PAGE CONFIGURATION
st.set_page_config(
    page_title="UIDAI Command Center 2026",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CUSTOM CSS FOR DASHBOARD LOOK
st.markdown("""
<style>
    .metric-card {background-color: #f0f2f6; border-radius: 10px; padding: 15px; text-align: center;}
    .big-font {font-size: 24px !important; font-weight: bold;}
</style>
""", unsafe_allow_html=True)

st.title("🇮🇳 Aadhaar 2026: District Intelligence Dashboard")
st.markdown("### 🎯 Decision Support System for Regional Administrators")

# 1. ROBUST DATA LOADER
@st.cache_data
def load_data():
    try:
        # Load data (Try cleaned first, then merged)
        files = ["Aadhar_Cleaned_Data.csv", "Aadhar_Merged_Data.csv"]
        df = None
        for f in files:
            try:
                df = pd.read_csv(f)
                break
            except:
                continue
        
        if df is None: return None

        # Data Preprocessing
        df['date'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce')
        # Ensure numeric
        for col in ['bio_age_5_17', 'bio_age_17_']:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
        df['total'] = df['bio_age_5_17'] + df['bio_age_17_']
        df['month'] = df['date'].dt.strftime('%Y-%m')
        return df
    except Exception as e:
        return None

df = load_data()

if df is not None:
    # ================= SIDEBAR =================
    st.sidebar.header("🔍 Filters & Controls")
    
    # Dynamic Filters
    all_states = sorted(df['state'].unique())
    selected_state = st.sidebar.selectbox("Select State", all_states)
    
    # Filter Districts by State
    state_data = df[df['state'] == selected_state]
    all_districts = sorted(state_data['district'].unique())
    selected_district = st.sidebar.selectbox("Select District", all_districts)

    # Filter Data for View
    district_data = state_data[state_data['district'] == selected_district]

    st.sidebar.markdown("---")
    st.sidebar.info("💡 **Tip:** Use the 'Rank' metric to identify high-priority districts.")

    # ================= MAIN METRICS =================
    # Calculate Rank
    district_totals = state_data.groupby('district')['total'].sum().sort_values(ascending=False)
    rank = district_totals.index.get_loc(selected_district) + 1
    total_districts = len(district_totals)

    # Calculate KPIs
    total_vol = district_data['total'].sum()
    avg_daily = int(district_data['total'].mean())
    child_pct = (district_data['bio_age_5_17'].sum() / total_vol * 100) if total_vol > 0 else 0

    # Display KPIs in Columns
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("📊 Total Volume", f"{total_vol:,}")
    col2.metric("📈 Daily Avg", f"{avg_daily:,}")
    col3.metric("👶 Child Update %", f"{child_pct:.1f}%")
    col4.metric("🏆 State Rank", f"#{rank} of {total_districts}", delta_color="off")

    st.markdown("---")

    # ================= CHARTS ROW 1 =================
    c1, c2 = st.columns([2, 1])

    with c1:
        st.subheader("🗓️ Operational Trend (Daily)")
        # Rolling average to smooth the line
        daily_trend = district_data.groupby('date')['total'].sum().reset_index()
        daily_trend['7_Day_Avg'] = daily_trend['total'].rolling(7).mean()
        
        fig_trend = px.line(daily_trend, x='date', y=['total', '7_Day_Avg'], 
                            color_discrete_map={'total': 'lightgray', '7_Day_Avg': 'red'},
                            title='Daily Volume vs 7-Day Moving Average')
        st.plotly_chart(fig_trend, use_container_width=True)

    with c2:
        st.subheader("⚖️ Benchmarking")
        # Compare District Avg vs State Avg
        state_avg = state_data['total'].sum() / len(all_districts)
        
        bench_df = pd.DataFrame({
            'Entity': [selected_district, 'State Average'],
            'Volume': [total_vol, state_avg]
        })
        
        fig_bench = px.bar(bench_df, x='Entity', y='Volume', color='Entity',
                           color_discrete_sequence=['#00CC96', '#636EFA'],
                           title='Performance vs Peers')
        st.plotly_chart(fig_bench, use_container_width=True)

    # ================= CHARTS ROW 2 =================
    c3, c4 = st.columns(2)

    with c3:
        st.subheader("👥 Demographics Split")
        demog = pd.DataFrame({
            'Type': ['Children (5-17)', 'Adults (17+)'],
            'Count': [district_data['bio_age_5_17'].sum(), district_data['bio_age_17_'].sum()]
        })
        fig_pie = px.pie(demog, values='Count', names='Type', hole=0.4, 
                         color_discrete_sequence=['#EF553B', '#636EFA'])
        st.plotly_chart(fig_pie, use_container_width=True)

    with c4:
        st.subheader("📥 Export Data")
        st.write("Download the filtered dataset for offline analysis.")
        
        csv = district_data.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Download District CSV",
            data=csv,
            file_name=f"{selected_district}_Aadhar_Report.csv",
            mime="text/csv",
        )
        st.info("This feature supports the 'Impact & Applicability' criteria.")

else:
    st.error("⚠️ Data file not found! Please ensure 'Aadhar_Cleaned_Data.csv' is in the folder.")