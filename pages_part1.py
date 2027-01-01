import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

def render_executive(dff, is_piv, rev, cogs, opex, gross_profit, net_op_profit, gp_margin, op_margin, opex_ratio, start_p, end_p):
    st.subheader(f"ملخص الأداء التنفيذي ({start_p} إلى {end_p}) — SAR")
    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("إجمالي الإيرادات (Revenue)", f"{rev:,.0f}")
    k2.metric("تكلفة العمليات (COGS)", f"{cogs:,.0f}", f"{(cogs/rev*100 if rev else 0):.1f}%", delta_color="inverse")
    k3.metric("مجمل الربح (Gross Profit)", f"{gross_profit:,.0f}", f"{gp_margin:.1f}% هامش")
    k4.metric("المصروفات الإدارية (OPEX)", f"{opex:,.0f}", f"{opex_ratio:.1f}%", delta_color="inverse")
    k5.metric("صافي الربح التشغيلي (EBIT)", f"{net_op_profit:,.0f}", f"{op_margin:.1f}% هامش")
    st.divider()
    c1, c2 = st.columns([2, 3])
    with c1:
        st.markdown("**هيكل توزيع الإيرادات (Revenue Pie)**")
        pie_df = pd.DataFrame({"البند": ["تكلفة العمليات (COGS)", "المصروفات الإدارية (OPEX)", "الربح التشغيلي (EBIT)"], "القيمة": [max(cogs, 0), max(opex, 0), max(net_op_profit, 0)]})
        fig_pie = px.pie(pie_df, names="البند", values="القيمة", hole=0.5, color="البند", color_discrete_map={"تكلفة العمليات (COGS)": "#F59E0B", "المصروفات الإدارية (OPEX)": "#EF4444", "الربح التشغيلي (EBIT)": "#10B981"})
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig_pie, width="stretch")
    with c2:
        st.markdown("**الأداء الشهري وهامش التشغيل**")
        fig_c = go.Figure()
        fig_c.add_trace(go.Bar(x=is_piv["Period"], y=is_piv["Revenue"], name="الإيرادات", marker_color="#2563EB"))
        fig_c.add_trace(go.Bar(x=is_piv["Period"], y=is_piv["Operating_Profit"], name="الربح التشغيلي", marker_color="#10B981"))
        fig_c.add_trace(go.Scatter(x=is_piv["Period"], y=is_piv["OP_Margin_%"], name="الهامش %", yaxis="y2", mode="lines+markers", line=dict(color="#F59E0B", width=3)))
        fig_c.update_layout(barmode="group", plot_bgcolor="white", yaxis=dict(title="SAR"), yaxis2=dict(title="%", overlaying="y", side="right", showgrid=False))
        st.plotly_chart(fig_c, width="stretch")

def render_income_statement(dff, is_piv, rev, cogs, opex, gross_profit, net_op_profit, gp_margin, op_margin):
    st.subheader("قائمة الدخل التحليلية (Income Statement - Common Size)")
    rows = [
        {"البند (Classification)": "إجمالي الإيرادات (Total Revenue)", "المبلغ (SAR)": rev, "التحليل الرأسي (%)": 100.0 if rev else 0},
        {"البند (Classification)": "(-) تكلفة العمليات (Direct COGS)", "المبلغ (SAR)": -cogs, "التحليل الرأسي (%)": (-cogs/rev*100) if rev else 0},
        {"البند (Classification)": "(=) مجمل الربح (Gross Profit)", "المبلغ (SAR)": gross_profit, "التحليل الرأسي (%)": gp_margin},
        {"البند (Classification)": "(-) المصروفات الإدارية (G&A OPEX)", "المبلغ (SAR)": -opex, "التحليل الرأسي (%)": (-opex/rev*100) if rev else 0},
        {"البند (Classification)": "(=) صافي الربح التشغيلي (Operating Profit / EBIT)", "المبلغ (SAR)": net_op_profit, "التحليل الرأسي (%)": op_margin},
    ]
    st.dataframe(pd.DataFrame(rows).style.format({"المبلغ (SAR)": "{:,.0f}", "التحليل الرأسي (%)": "{:.2f}%"}), width="stretch")
    st.divider()
    st.subheader("تحليل هامش الربح حسب المشروع (Project Profit Margin)")
    temp_df = dff[dff["Statement_Type"] == "IS"].copy()
    if "Project_ID" not in temp_df.columns:
        temp_df["Project_ID"] = "عام / غير محدد"
    p_piv = temp_df.pivot_table(index="Project_ID", columns="Section_Group", values="Net_Amount", aggfunc="sum", fill_value=0).reset_index()
    for col in ["Revenue", "COGS", "OPEX"]:
        if col not in p_piv.columns: p_piv[col] = 0.0
    p_piv["Profit"] = p_piv["Revenue"] - p_piv["COGS"] - p_piv["OPEX"]
    p_piv["Margin"] = np.where(p_piv["Revenue"] > 0, (p_piv["Profit"] / p_piv["Revenue"]) * 100, 0)
    p_piv = p_piv.sort_values("Profit", ascending=False)
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("**جدول ربحية المشاريع (شامل البنود العامة للمطابقة)**")
        disp = p_piv[["Project_ID", "Revenue", "Profit", "Margin"]].copy()
        disp.columns = ["المشروع (Project)", "الإيراد (Revenue)", "الربح (Profit)", "الهامش (Margin %)"]
        disp["المؤشر"] = disp["الهامش (Margin %)"].clip(0, 100)
        st.dataframe(disp, column_config={"الإيراد (Revenue)": st.column_config.NumberColumn(format="%,.0f SAR"), "الربح (Profit)": st.column_config.NumberColumn(format="%,.0f SAR"), "الهامش (Margin %)": st.column_config.NumberColumn(format="%.1f%%"), "المؤشر": st.column_config.ProgressColumn("مؤشر الهامش", min_value=0, max_value=100, format="%.0f%%")}, hide_index=True, width="stretch")
    with c2:
        st.markdown("**توزيع الأرباح بين المشاريع الفعلية (100% Projects Share)**")
        pos = p_piv[(p_piv["Profit"] > 0) & (~p_piv["Project_ID"].str.contains("عام"))].copy()
        if not pos.empty:
            fig_p = px.pie(pos, names="Project_ID", values="Profit", hole=0.45)
            fig_p.update_traces(textposition="inside", textinfo="percent")
            fig_p.update_layout(height=380, legend=dict(orientation="h", y=-0.2))
            st.plotly_chart(fig_p, width="stretch")

def render_cvp(rev, cogs, opex, net_op_profit):
    st.subheader("تحليل التعادل والرافعة التشغيلية (CVP & DOL)")
    cm = rev - cogs
    cm_r = (cm / rev) if rev > 0 else 0
    bep = (opex / cm_r) if cm_r > 0 else 0
    mos = rev - bep
    dol = (cm / net_op_profit) if net_op_profit > 0 else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("هامش المساهمة (CM Ratio)", f"{cm_r*100:.1f}%", f"{cm:,.0f} SAR")
    c2.metric("نقطة التعادل (Break-Even)", f"{bep:,.0f} SAR")
    c3.metric("هامش الأمان (Margin of Safety)", f"{mos:,.0f} SAR")
    c4.metric("الرافعة التشغيلية (DOL)", f"{dol:.2f}x")
    x = np.linspace(0, max(rev * 1.3, bep * 1.3, 1000), 50)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=x, name="الإيرادات", line=dict(color="#2563EB", width=3)))
    fig.add_trace(go.Scatter(x=x, y=opex + x * (1 - cm_r), name="التكاليف الكلية", line=dict(color="#EF4444", width=3)))
    st.plotly_chart(fig, width="stretch")

