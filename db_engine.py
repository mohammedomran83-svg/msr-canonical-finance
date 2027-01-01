import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, URL

def get_cloud_engine():
    if "SUPABASE_URL" in st.secrets:
        return create_engine(st.secrets["SUPABASE_URL"])
    
    host_parts = ["aws-0-eu-west-1", "pooler", "supabase", "com"]
    cloud_url = URL.create(
        drivername="postgresql+psycopg",
        username="postgres.vakdbcodbqtjbdtzqemf",
        password="Yazeed2011*#",
        host=".".join(host_parts),
        port=5432,
        database="postgres"
    )
    return create_engine(cloud_url)

@st.cache_data(ttl=600)
def load_cma_data():
    engine = get_cloud_engine()
    query = """
    SELECT 
        TO_CHAR(t.posting_date, 'YYYY-MM') AS "Period",
        c.statement_type AS "Statement_Type",
        c.section_group AS "Section_Group",
        COALESCE(t.source_account_code, c.canonical_account_id) AS "Account_Code",
        COALESCE(m.source_account_name, c.canonical_account_name) AS "Account_Name",
        COALESCE(m3.name3, COALESCE(m.source_account_name, c.canonical_account_name)) AS "Main3_Name",
        COALESCE(NULLIF(t.project_id, ''), 'عام / غير محدد') AS "Project_ID",
        t.cost_center AS "Cost_Center",
        SUM(t.net_amount) AS "Net_Amount"
    FROM canonical_gl_transactions t
    INNER JOIN canonical_coa c ON t.canonical_account_id = c.canonical_account_id
    LEFT JOIN erp_account_mapping m ON t.source_system = m.source_system AND t.source_account_code = m.source_account_code
    LEFT JOIN canonical_main_3digit m3 ON LEFT(t.source_account_code, 3) = m3.code3
    WHERE c.canonical_account_id <> 'UNMAPPED'
    GROUP BY 
        TO_CHAR(t.posting_date, 'YYYY-MM'),
        c.statement_type,
        c.section_group,
        COALESCE(t.source_account_code, c.canonical_account_id),
        COALESCE(m.source_account_name, c.canonical_account_name),
        COALESCE(m3.name3, COALESCE(m.source_account_name, c.canonical_account_name)),
        COALESCE(NULLIF(t.project_id, ''), 'عام / غير محدد'),
        t.cost_center
    """
    return pd.read_sql(query, engine)
