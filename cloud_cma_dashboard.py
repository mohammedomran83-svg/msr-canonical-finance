import numpy as np
import streamlit as st
from db_engine import load_cma_data
from pages_part1 import render_executive, render_income_statement
from pages_part2 import render_ifrs_balance_sheet
from pages_part3 import render_contractor_cash_page

st.set_page_config(page_title="منصة التحليل المالي القياسية - المسار", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .main { background-color: #F8FAFC; direction: rtl; text-align: right; }
    .stMetric { background-color: #FFFFFF; padding: 14px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.04); border-right: 4px solid #2563EB; }
    div[data-testid="stSidebar"] { background-color: #0F172A; color: white; }
    h1, h2, h3 { color: #1E293B; font-family: 'Segoe UI', Tahoma, sans-serif; }
</style>
""", unsafe_allow_html=True)

df = load_cma_data()

with st.sidebar:
    st.title("📊 المسار | CMA Analytics")
    st.caption("Canonical Data Model Platform")
    st.divider()
    page = st.radio("التقارير الرئيسية:", [
        "1. القيادة التنفيذية (Executive Overview)",
        "2. قائمة الدخل والمشاريع (Income & Projects)",
        "3. قائمة المركز المالي (IFRS Balance Sheet)",
        "4. المسحوبات النقدية للمقاولين (Contractor Cash)"
    ])
    st.divider()
    if st.button("🔄 تحديث البيانات الآن"):
        st.cache_data.clear()
        st.rerun()

if page == "4. المسحوبات النقدية للمقاولين (Contractor Cash)":
    render_contractor_cash_page()
else:
    periods = sorted(df["Period"].unique()) if not df.empty else ["2026-01"]
    default_start = periods.index("2026-01") if "2026-01" in periods else 0

    col_f1, col_f2, col_f3 = st.columns([2, 2, 2])
    with col_f1:
        start_p = st.selectbox("من فترة:", periods, index=default_start)
    with col_f2:
        end_p = st.selectbox("إلى فترة:", periods, index=len(periods)-1)
    with col_f3:
        cc_filter = st.multiselect("مركز التكلفة:", ["01", "02"], default=["01", "02"],
                                   format_func=lambda x: "01 - إداري (Admin)" if x == "01" else "02 - عمليات (Operation)")

    dff = df[(df["Period"] >= start_p) & (df["Period"] <= end_p) & (df["Cost_Center"].isin(cc_filter))]

    rev = dff[dff["Section_Group"] == "Revenue"]["Net_Amount"].sum()
    cogs = dff[dff["Section_Group"] == "COGS"]["Net_Amount"].sum()
    opex = dff[dff["Section_Group"] == "OPEX"]["Net_Amount"].sum()
    gross_profit = rev - cogs
    net_op_profit = gross_profit - opex

    gp_margin = (gross_profit / rev * 100) if rev else 0
    op_margin = (net_op_profit / rev * 100) if rev else 0
    opex_ratio = (opex / rev * 100) if rev else 0

    is_piv = dff[dff["Statement_Type"] == "IS"].pivot_table(index="Period", columns="Section_Group", values="Net_Amount", aggfunc="sum", fill_value=0).reset_index()
    for col in ["Revenue", "COGS", "OPEX"]:
        if col not in is_piv.columns:
            is_piv[col] = 0.0
    is_piv["Gross_Profit"] = is_piv["Revenue"] - is_piv["COGS"]
    is_piv["Operating_Profit"] = is_piv["Gross_Profit"] - is_piv["OPEX"]
    is_piv["GP_Margin_%"] = np.where(is_piv["Revenue"] > 0, (is_piv["Gross_Profit"] / is_piv["Revenue"]) * 100, 0)
    is_piv["OP_Margin_%"] = np.where(is_piv["Revenue"] > 0, (is_piv["Operating_Profit"] / is_piv["Revenue"]) * 100, 0)
    is_piv["MoM_Rev_Growth_%"] = is_piv["Revenue"].pct_change() * 100

    if page == "1. القيادة التنفيذية (Executive Overview)":
        render_executive(dff, is_piv, rev, cogs, opex, gross_profit, net_op_profit, gp_margin, op_margin, opex_ratio, start_p, end_p)
    elif page == "2. قائمة الدخل والمشاريع (Income & Projects)":
        render_income_statement(dff, is_piv, rev, cogs, opex, gross_profit, net_op_profit, gp_margin, op_margin)
    elif page == "3. قائمة المركز المالي (IFRS Balance Sheet)":
        render_ifrs_balance_sheet(df, end_p)
