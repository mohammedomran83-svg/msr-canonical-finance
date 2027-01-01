import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

def render_pareto(dff):
    st.subheader("تحليل باريتو (80/20) على مستوى الحسابات الرئيسية")
    exp_acc = dff[dff["Section_Group"].isin(["COGS", "OPEX"])].copy()
    exp_acc["Main_Label"] = exp_acc["Account_Code"].apply(lambda x: str(x)[:3] + "00000") + " - " + exp_acc["Main3_Name"]
    pareto = exp_acc.groupby("Main_Label", as_index=False)["Net_Amount"].sum().sort_values("Net_Amount", ascending=False)
    pareto = pareto[pareto["Net_Amount"] > 0].head(20)
    tot = exp_acc["Net_Amount"].sum()
    pareto["Cum_Pct"] = (pareto["Net_Amount"].cumsum() / tot * 100) if tot > 0 else 0

    fig = go.Figure()
    fig.add_trace(go.Bar(x=pareto["Main_Label"], y=pareto["Net_Amount"], name="المصروف (SAR)", marker_color="#2563EB"))
    fig.add_trace(go.Scatter(x=pareto["Main_Label"], y=pareto["Cum_Pct"], name="التراكمي %", yaxis="y2", mode="lines+markers", line=dict(color="#EF4444", width=3)))
    fig.add_hline(y=80, yref="y2", line_dash="dash", line_color="#10B981", annotation_text="حد 80%")
    fig.update_layout(plot_bgcolor="white", height=420, yaxis=dict(title="SAR"), yaxis2=dict(title="%", overlaying="y", side="right", range=[0, 105], showgrid=False))
    st.plotly_chart(fig, width="stretch")

def classify_ifrs_row(row):
    c = str(row["Account_Code"]).strip()
    if c.startswith("11"): return "1. الأصول المتداولة (Current Assets)"
    if c.startswith("1"): return "2. الأصول غير المتداولة (Non-Current Assets)"
    if c.startswith(("3", "28", "29")): return "3. حقوق الملكية (Shareholders' Equity)"
    if c.startswith("21"): return "4. الالتزامات غير المتداولة (Non-Current Liabilities)"
    return "5. الالتزامات المتداولة (Current Liabilities)"

def render_ifrs_balance_sheet(full_df, end_p):
    st.subheader(f"قائمة المركز المالي التراكمية كما في ({end_p}) — IFRS")
    bs_df = full_df[(full_df["Statement_Type"] == "BS") & (full_df["Period"] <= end_p)].copy()
    if bs_df.empty:
        st.info("لا توجد بيانات مركز مالي.")
        return

    bs_df["IFRS_Category"] = bs_df.apply(classify_ifrs_row, axis=1)
    bs_df["Main8"] = bs_df["Account_Code"].apply(lambda x: str(x)[:3] + "00000" if len(str(x)) >= 3 else str(x))
    bs_df["Signed_Balance"] = bs_df.apply(lambda r: r["Net_Amount"] if str(r["Account_Code"]).startswith("1") else -r["Net_Amount"], axis=1)

    ca = bs_df[bs_df["IFRS_Category"].str.startswith("1.")]["Signed_Balance"].sum()
    nca = bs_df[bs_df["IFRS_Category"].str.startswith("2.")]["Signed_Balance"].sum()
    tot_assets = ca + nca

    is_cum = full_df[(full_df["Statement_Type"] == "IS") & (full_df["Period"] <= end_p)]
    cum_profit = is_cum[is_cum["Section_Group"] == "Revenue"]["Net_Amount"].sum() - is_cum[is_cum["Section_Group"].isin(["COGS", "OPEX"])]["Net_Amount"].sum()

    eq_base = bs_df[bs_df["IFRS_Category"].str.startswith("3.")]["Signed_Balance"].sum()
    eq_total = eq_base + cum_profit
    ncl = bs_df[bs_df["IFRS_Category"].str.startswith("4.")]["Signed_Balance"].sum()
    cl = bs_df[bs_df["IFRS_Category"].str.startswith("5.")]["Signed_Balance"].sum()
    tot_eq_liab = eq_total + ncl + cl

    nwc = ca - cl
    curr_ratio = (ca / cl) if cl > 0 else 0

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي الأصول (Total Assets)", f"{tot_assets:,.0f} SAR")
    k2.metric("صافي رأس المال العامل (NWC)", f"{nwc:,.0f} SAR")
    k3.metric("نسبة التداول (Current Ratio)", f"{curr_ratio:.2f}x")
    k4.metric("حقوق الملكية والالتزامات", f"{tot_eq_liab:,.0f} SAR", f"الفرق: {(tot_assets - tot_eq_liab):,.0f}")

    st.divider()
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**قائمة المركز المالي المجمعة (IFRS Summary)**")
        summary = [
            {"البند (IFRS Classification)": "الأصول المتداولة (Current Assets)", "المبلغ (SAR)": ca, "الوزن (%)": (ca/tot_assets*100) if tot_assets else 0},
            {"البند (IFRS Classification)": "الأصول غير المتداولة (Non-Current Assets)", "المبلغ (SAR)": nca, "الوزن (%)": (nca/tot_assets*100) if tot_assets else 0},
            {"البند (IFRS Classification)": "(=) إجمالي الأصول (Total Assets)", "المبلغ (SAR)": tot_assets, "الوزن (%)": 100.0 if tot_assets else 0},
            {"البند (IFRS Classification)": "حقوق الملكية والأرباح المبقاة (Total Equity)", "المبلغ (SAR)": eq_total, "الوزن (%)": (eq_total/tot_eq_liab*100) if tot_eq_liab else 0},
            {"البند (IFRS Classification)": "الالتزامات غير المتداولة (Non-Current Liabilities)", "المبلغ (SAR)": ncl, "الوزن (%)": (ncl/tot_eq_liab*100) if tot_eq_liab else 0},
            {"البند (IFRS Classification)": "الالتزامات المتداولة (Current Liabilities)", "المبلغ (SAR)": cl, "الوزن (%)": (cl/tot_eq_liab*100) if tot_eq_liab else 0},
            {"البند (IFRS Classification)": "(=) إجمالي حقوق الملكية والالتزامات", "المبلغ (SAR)": tot_eq_liab, "الوزن (%)": 100.0 if tot_eq_liab else 0},
        ]
        st.dataframe(pd.DataFrame(summary).style.format({"المبلغ (SAR)": "{:,.0f}", "الوزن (%)": "{:.1f}%"}), width="stretch")

    with c2:
        st.markdown("**هيكل الأصول والتمويل (IFRS Pie Chart)**")
        pie_df = pd.DataFrame({"البند": ["أصول متداولة", "أصول غير متداولة", "حقوق ملكية", "التزامات غير متداولة", "التزامات متداولة"], "القيمة": [max(ca, 0), max(nca, 0), max(eq_total, 0), max(ncl, 0), max(cl, 0)]})
        fig_p = px.pie(pie_df[pie_df["القيمة"] > 0], names="البند", values="القيمة", hole=0.45)
        fig_p.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_p, width="stretch")

    st.divider()
    st.markdown("**الحسابات الرئيسية (مستوى 3 أرقام + أصفار) تحت بنود المركز المالي**")
    main_bs = bs_df.groupby(["IFRS_Category", "Main8"], as_index=False).agg(Title=("Main3_Name", "first"), Bal=("Signed_Balance", "sum")).sort_values(["IFRS_Category", "Main8"])
    main_bs["الحساب الرئيسي (Main Account)"] = main_bs["Main8"] + " - " + main_bs["Title"]
    disp = main_bs[["IFRS_Category", "الحساب الرئيسي (Main Account)", "Bal"]]
    disp.columns = ["التصنيف الدولي (IFRS Section)", "الحساب الرئيسي (Main Account)", "الرصيد (SAR)"]
    st.dataframe(disp.style.format({"الرصيد (SAR)": "{:,.0f}"}), hide_index=True, width="stretch")

def render_sim_spc(is_piv, rev, cogs, opex, net_op_profit):
    st.subheader("محاكاة السيناريوهات (What-If) وحدود الرقابة الإحصائية (±2σ)")
    s1, s2, s3 = st.columns(3)
    p_c = s1.slider("تغير سعر البيع (%)", -30, 30, 0)
    v_c = s2.slider("تغير حجم المبيعات (%)", -30, 30, 0)
    c_c = s3.slider("تغير تكلفة العمليات (%)", -30, 30, 0)
    s_rev = rev * (1 + p_c/100) * (1 + v_c/100)
    s_cogs = cogs * (1 + v_c/100) * (1 + c_c/100)
    s_prof = (s_rev - s_cogs) - opex
    m1, m2, m3 = st.columns(3)
    m1.metric("الإيراد المتوقع", f"{s_rev:,.0f}", f"{(s_rev - rev):+,.0f}")
    m2.metric("التكلفة المتغيرة المتوقعة", f"{s_cogs:,.0f}", f"{(s_cogs - cogs):+,.0f}")
    m3.metric("الربح التشغيلي المتوقع", f"{s_prof:,.0f}", f"{(s_prof - net_op_profit):+,.0f}")
