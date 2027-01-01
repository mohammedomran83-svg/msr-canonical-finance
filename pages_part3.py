import pandas as pd
import plotly.express as px
import streamlit as st
from db_engine import get_cloud_engine

@st.cache_data(ttl=600)
def load_contractor_cash():
    engine = get_cloud_engine()
    query = """
    SELECT 
        global_cash_id AS "Global_Cash_ID",
        source_system AS "Source_System",
        posting_date AS "Posting_Date",
        contractor_code AS "Contractor_Code",
        contractor_name AS "Contractor_Name",
        category_code AS "Category_Code",
        project_id AS "Project_ID",
        voucher_number AS "Voucher_Number",
        cash_amount AS "Cash_Amount",
        updated_at AS "Updated_At"
    FROM canonical_contractor_cash
    """
    return pd.read_sql(query, engine)

def render_contractor_cash_page():
    st.subheader("التحليل المالي للمسحوبات النقدية للمقاولين والمشاريع (SAR)")
    df_c = load_contractor_cash()

    if df_c.empty:
        st.info("الجدول القياسي للمسحوبات النقدية جاهز؛ بانتظار ربط استعلام سحب المقاولين لتعبئة البيانات.")
        return

    df_c["Posting_Date"] = pd.to_datetime(df_c["Posting_Date"])
    c1, c2, c3, c4, c5 = st.columns([1.5, 1.5, 2, 1.5, 2])
    with c1:
        d_from = st.date_input("من تاريخ:", value=df_c["Posting_Date"].min().date())
    with c2:
        d_to = st.date_input("إلى تاريخ:", value=df_c["Posting_Date"].max().date())
    with c3:
        projs = ["الكل"] + sorted(df_c["Project_ID"].dropna().unique().tolist())
        sel_proj = st.selectbox("المشروع:", projs)
    with c4:
        cats = ["الكل"] + sorted(df_c["Category_Code"].dropna().unique().tolist())
        sel_cat = st.selectbox("التصنيف:", cats)
    with c5:
        search_txt = st.text_input("بحث (كود أو اسم المقاول):", "")

    f = df_c[(df_c["Posting_Date"].dt.date >= d_from) & (df_c["Posting_Date"].dt.date <= d_to)]
    if sel_proj != "الكل":
        f = f[f["Project_ID"] == sel_proj]
    if sel_cat != "الكل":
        f = f[f["Category_Code"] == sel_cat]
    if search_txt.strip():
        f = f[f["Contractor_Name"].str.contains(search_txt, case=False, na=False) | f["Contractor_Code"].str.contains(search_txt, case=False, na=False)]

    tot_cash = f["Cash_Amount"].sum()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي النقد المسحوب", f"{tot_cash:,.0f} SAR")
    k2.metric("عدد الدفعات", f"{len(f):,}")
    k3.metric("عدد المقاولين", f"{f['Contractor_Code'].nunique():,}")
    k4.metric("عدد المشاريع", f"{f['Project_ID'].nunique():,}")

    st.divider()
    g1, g2 = st.columns([2, 3])
    with g1:
        st.markdown("**توزيع المسحوبات حسب التصنيف (Category Share)**")
        cat_df = f.groupby("Category_Code", as_index=False)["Cash_Amount"].sum()
        fig_p = px.pie(cat_df, names="Category_Code", values="Cash_Amount", hole=0.45)
        fig_p.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_p, width="stretch")

    with g2:
        st.markdown("**أعلى 10 مقاولين سحباً للنقدية (Top 10 Contractors)**")
        top10 = f.groupby("Contractor_Name", as_index=False)["Cash_Amount"].sum().sort_values("Cash_Amount", ascending=False).head(10)
        fig_b = px.bar(top10, x="Cash_Amount", y="Contractor_Name", orientation="h", color_discrete_sequence=["#2563EB"])
        fig_b.update_layout(plot_bgcolor="white", yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_b, width="stretch")

    st.divider()
    grp = f.groupby(["Contractor_Code", "Contractor_Name", "Category_Code", "Project_ID"], as_index=False).agg(
        الدفعات=("Cash_Amount", "count"),
        المسحوب=("Cash_Amount", "sum")
    ).sort_values("المسحوب", ascending=False)
    grp["الوزن %"] = (grp["المسحوب"] / tot_cash * 100) if tot_cash > 0 else 0
    grp.columns = ["كود المقاول", "اسم المقاول", "التصنيف", "المشروع", "الدفعات", "إجمالي المسحوب (SAR)", "الوزن %"]
    st.dataframe(grp.style.format({"إجمالي المسحوب (SAR)": "{:,.0f}", "الوزن %": "{:.2f}%"}), hide_index=True, width="stretch")
