import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# ─────────────────────────────────────────────
# إعداد الصفحة
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="نظام إدارة دورة حياة البيانات",
    layout="wide",
    page_icon="🔄",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@300;400;500;700;800&display=swap');
* { font-family: 'Tajawal', sans-serif !important; }
.stApp { background: linear-gradient(135deg, #0f1117 0%, #1a1f2e 100%); }
h1,h2,h3 { color: #00d4ff !important; }
.metric-card {
    background: linear-gradient(135deg, #1e2533, #252d3d);
    border: 1px solid #00d4ff33;
    border-radius: 12px;
    padding: 20px;
    text-align: center;
    margin: 5px;
}
.metric-number { font-size: 2.5rem; font-weight: 800; color: #00d4ff; }
.metric-label  { font-size: 0.9rem; color: #8892a4; margin-top: 5px; }
.success-box { background: #0d2818; border: 1px solid #00ff8844; border-radius: 8px; padding: 12px 20px; color: #00ff88; margin: 10px 0; }
.warning-box { background: #2a1f0d; border: 1px solid #ffaa0044; border-radius: 8px; padding: 12px 20px; color: #ffaa00; margin: 10px 0; }
.info-box    { background: #0d1a2a; border: 1px solid #00d4ff44; border-radius: 8px; padding: 12px 20px; color: #00d4ff; margin: 10px 0; }
.section-title { font-size: 1.2rem; font-weight: 700; color: #00d4ff; border-bottom: 2px solid #00d4ff33; padding-bottom: 8px; margin: 20px 0 15px 0; }
.stButton > button { background: linear-gradient(135deg, #00d4ff, #0099bb) !important; color: #000 !important; font-weight: 700 !important; border: none !important; border-radius: 8px !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# قاعدة البيانات
# ─────────────────────────────────────────────
DB = "lifecycle.db"

def get_conn():
    return sqlite3.connect(DB)

def init_db():
    conn = get_conn()
    conn.execute("""CREATE TABLE IF NOT EXISTS _lifecycle_logs (
        log_id     INTEGER PRIMARY KEY AUTOINCREMENT,
        table_name TEXT NOT NULL,
        row_id     TEXT NOT NULL,
        action     TEXT NOT NULL,
        user       TEXT NOT NULL,
        timestamp  TEXT NOT NULL,
        details    TEXT
    )""")
    conn.commit()
    conn.close()

def log_action(table_name, row_id, action, user, details=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO _lifecycle_logs (table_name,row_id,action,user,timestamp,details) VALUES (?,?,?,?,?,?)",
        (table_name, str(row_id), action, user, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), details)
    )
    conn.commit()
    conn.close()

def get_tables():
    conn = get_conn()
    cur = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE '_lifecycle%' ORDER BY name")
    tables = [r[0] for r in cur.fetchall()]
    conn.close()
    return tables

def get_columns(table):
    conn = get_conn()
    cur = conn.execute(f"PRAGMA table_info('{table}')")
    cols = cur.fetchall()
    conn.close()
    return cols

def get_primary_key(table):
    cols = get_columns(table)
    for c in cols:
        if c[5] == 1:
            return c[1]
    return cols[0][1] if cols else "id"

def get_table_data(table):
    conn = get_conn()
    df = pd.read_sql(f"SELECT * FROM '{table}'", conn)
    conn.close()
    return df

def import_file(file, table_name):
    if file.name.endswith('.csv'):
        df = pd.read_csv(file)
    else:
        df = pd.read_excel(file)
    df.columns = [c.strip().replace(" ","_") for c in df.columns]
    conn = get_conn()
    df.to_sql(table_name, conn, if_exists='replace', index=False)
    conn.commit()
    conn.close()
    pk_col = df.columns[0]
    for _, row in df.iterrows():
        log_action(table_name, row[pk_col], "CREATE", "system", "استيراد من ملف")
    return len(df), list(df.columns)


# ─────────────────────────────────────────────
# تهيئة
# ─────────────────────────────────────────────
init_db()
tables = get_tables()

# ─────────────────────────────────────────────
# الشريط الجانبي
# ─────────────────────────────────────────────
st.sidebar.markdown("## 🔄 دورة حياة البيانات")
st.sidebar.markdown("---")

menu = st.sidebar.radio("القائمة", [
    "🏠 لوحة التحكم",
    "📥 رفع جدول",
    "📋 عرض البيانات",
    "➕ إضافة / حذف سجل",
    "✏️ تعديل سجل",
    "📜 سجل العمليات",
    "📈 التقارير",
    "🔔 التنبيهات"
])

selected_table = None
if tables:
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📁 الجداول")
    selected_table = st.sidebar.selectbox("اختر جدول", tables)


# ─────────────────────────────────────────────
# 🏠 لوحة التحكم
# ─────────────────────────────────────────────
if menu == "🏠 لوحة التحكم":
    st.markdown("# 🔄 نظام إدارة دورة حياة البيانات")
    st.markdown("### ارفع أي جدول وتابع دورة حياة بياناته تلقائياً")
    st.markdown("---")

    conn = get_conn()
    total_logs = pd.read_sql("SELECT COUNT(*) as c FROM _lifecycle_logs", conn).iloc[0]['c']
    total_rows = sum([pd.read_sql(f"SELECT COUNT(*) as c FROM '{t}'", conn).iloc[0]['c'] for t in tables]) if tables else 0
    creates = pd.read_sql("SELECT COUNT(*) as c FROM _lifecycle_logs WHERE action='CREATE'", conn).iloc[0]['c']
    deletes = pd.read_sql("SELECT COUNT(*) as c FROM _lifecycle_logs WHERE action='DELETE'", conn).iloc[0]['c']
    conn.close()

    c1,c2,c3,c4 = st.columns(4)
    c1.markdown(f'<div class="metric-card"><div class="metric-number">{len(tables)}</div><div class="metric-label">📁 الجداول</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="metric-card"><div class="metric-number">{total_rows}</div><div class="metric-label">📄 السجلات</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="metric-card"><div class="metric-number">{total_logs}</div><div class="metric-label">📜 العمليات</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="metric-card"><div class="metric-number">{deletes}</div><div class="metric-label">🗑️ المحذوفات</div></div>', unsafe_allow_html=True)

    st.markdown("---")
    if not tables:
        st.markdown('<div class="info-box">👋 ابدأ برفع ملف Excel أو CSV من قائمة 📥 رفع جدول</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="section-title">📁 الجداول الموجودة</div>', unsafe_allow_html=True)
        for t in tables:
            conn = get_conn()
            count = pd.read_sql(f"SELECT COUNT(*) as c FROM '{t}'", conn).iloc[0]['c']
            conn.close()
            cols = [c[1] for c in get_columns(t)]
            st.markdown(f'<div class="info-box"><b>📁 {t}</b> | {count} سجل | الأعمدة: {", ".join(cols[:6])}{"..." if len(cols)>6 else ""}</div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown('<div class="section-title">⚡ آخر العمليات</div>', unsafe_allow_html=True)
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM _lifecycle_logs ORDER BY timestamp DESC LIMIT 10", conn)
    conn.close()
    if not df.empty:
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("لا توجد عمليات بعد")


# ─────────────────────────────────────────────
# 📥 رفع جدول
# ─────────────────────────────────────────────
elif menu == "📥 رفع جدول":
    st.markdown("# 📥 رفع جدول جديد")
    st.markdown("ارفع أي ملف Excel أو CSV وسيتم تحليله تلقائياً وتتبع دورة حياة بياناته")
    st.markdown("---")

    uploaded = st.file_uploader("اختر ملف", type=['xlsx','xls','csv'])

    if uploaded:
        try:
            if uploaded.name.endswith('.csv'):
                preview = pd.read_csv(uploaded)
            else:
                preview = pd.read_excel(uploaded)
            uploaded.seek(0)

            st.markdown('<div class="section-title">👁️ معاينة البيانات</div>', unsafe_allow_html=True)
            st.dataframe(preview.head(5), use_container_width=True)
            st.info(f"📊 {len(preview)} صف | {len(preview.columns)} عمود | الأعمدة: {', '.join(preview.columns.tolist())}")

            table_name = st.text_input("اسم الجدول", value=uploaded.name.split('.')[0].replace(' ','_'))

            if st.button("✅ رفع الجدول"):
                count, cols = import_file(uploaded, table_name)
                st.markdown(f'<div class="success-box">✅ تم رفع <b>{table_name}</b> بنجاح! {count} سجل | {", ".join(cols)}</div>', unsafe_allow_html=True)
                st.balloons()

        except Exception as e:
            st.error(f"خطأ: {e}")

    st.markdown("---")
    with st.expander("📝 إنشاء جدول يدوياً"):
        new_table  = st.text_input("اسم الجدول")
        cols_input = st.text_area("أسماء الأعمدة (كل عمود في سطر)")
        if st.button("إنشاء"):
            if new_table and cols_input:
                cols_list = [c.strip().replace(" ","_") for c in cols_input.strip().split('\n') if c.strip()]
                cols_sql  = ", ".join([f'"{c}" TEXT' for c in cols_list])
                conn = get_conn()
                conn.execute(f'CREATE TABLE IF NOT EXISTS "{new_table}" (id INTEGER PRIMARY KEY AUTOINCREMENT, {cols_sql})')
                conn.commit()
                conn.close()
                st.markdown(f'<div class="success-box">✅ تم إنشاء جدول <b>{new_table}</b></div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────
# 📋 عرض البيانات
# ─────────────────────────────────────────────
elif menu == "📋 عرض البيانات":
    st.markdown("# 📋 عرض البيانات")
    if not tables:
        st.markdown('<div class="warning-box">⚠️ لا يوجد جداول. ارفع جدول أولاً</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="info-box">📁 الجدول: <b>{selected_table}</b></div>', unsafe_allow_html=True)
        df = get_table_data(selected_table)
        search = st.text_input("🔍 بحث")
        if search:
            mask = df.astype(str).apply(lambda x: x.str.contains(search, case=False)).any(axis=1)
            df   = df[mask]
        if df.empty:
            st.info("لا توجد بيانات")
        else:
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.info(f"📊 {len(df)} سجل")


# ─────────────────────────────────────────────
# ➕ إضافة / حذف
# ─────────────────────────────────────────────
elif menu == "➕ إضافة / حذف سجل":
    st.markdown("# ➕ إضافة / حذف سجل")
    if not tables:
        st.markdown('<div class="warning-box">⚠️ لا يوجد جداول</div>', unsafe_allow_html=True)
    else:
        tab1, tab2 = st.tabs(["➕ إضافة سجل", "🗑️ حذف سجل"])

        with tab1:
            st.markdown(f'<div class="info-box">📁 الجدول: <b>{selected_table}</b></div>', unsafe_allow_html=True)
            cols = get_columns(selected_table)
            user = st.text_input("اسم المستخدم *", key="add_user")
            new_vals = {}
            for col in cols:
                if col[5] == 1: continue
                new_vals[col[1]] = st.text_input(f"{col[1]}", key=f"add_{col[1]}")
            if st.button("✅ إضافة"):
                if not user:
                    st.error("أدخل اسم المستخدم")
                else:
                    keys = ", ".join([f'"{k}"' for k in new_vals])
                    qs   = ", ".join(["?" for _ in new_vals])
                    conn = get_conn()
                    cur  = conn.execute(f'INSERT INTO "{selected_table}" ({keys}) VALUES ({qs})', list(new_vals.values()))
                    new_id = cur.lastrowid
                    conn.commit()
                    conn.close()
                    log_action(selected_table, new_id, "CREATE", user, "إضافة سجل جديد")
                    st.markdown(f'<div class="success-box">✅ تم الإضافة! رقم السجل: {new_id}</div>', unsafe_allow_html=True)

        with tab2:
            pk = get_primary_key(selected_table)
            all_data = get_table_data(selected_table)
            if not all_data.empty:
                del_pk   = st.selectbox(f"اختر {pk}", all_data[pk].tolist())
                del_user = st.text_input("اسم المستخدم *", key="del_user")
                if st.button("🗑️ حذف"):
                    if not del_user:
                        st.error("أدخل اسم المستخدم")
                    else:
                        conn = get_conn()
                        conn.execute(f'DELETE FROM "{selected_table}" WHERE "{pk}"=?', [del_pk])
                        conn.commit()
                        conn.close()
                        log_action(selected_table, del_pk, "DELETE", del_user, f"حذف السجل {del_pk}")
                        st.markdown('<div class="success-box">✅ تم الحذف!</div>', unsafe_allow_html=True)
            else:
                st.info("الجدول فارغ")


# ─────────────────────────────────────────────
# ✏️ تعديل
# ─────────────────────────────────────────────
elif menu == "✏️ تعديل سجل":
    st.markdown("# ✏️ تعديل سجل")
    if not tables:
        st.markdown('<div class="warning-box">⚠️ لا يوجد جداول</div>', unsafe_allow_html=True)
    else:
        pk       = get_primary_key(selected_table)
        all_data = get_table_data(selected_table)
        if all_data.empty:
            st.info("الجدول فارغ")
        else:
            selected_pk = st.selectbox(f"اختر {pk}", all_data[pk].tolist())
            row  = all_data[all_data[pk] == selected_pk].iloc[0]
            cols = get_columns(selected_table)
            user = st.text_input("اسم المستخدم *")
            new_vals = {}
            for col in cols:
                if col[5] == 1: continue
                new_vals[col[1]] = st.text_input(f"{col[1]}", value=str(row[col[1]]) if pd.notna(row[col[1]]) else "")
            if st.button("💾 حفظ التعديل"):
                if not user:
                    st.error("أدخل اسم المستخدم")
                else:
                    set_clause = ", ".join([f'"{k}"=?' for k in new_vals])
                    vals = list(new_vals.values()) + [selected_pk]
                    conn = get_conn()
                    conn.execute(f'UPDATE "{selected_table}" SET {set_clause} WHERE "{pk}"=?', vals)
                    conn.commit()
                    conn.close()
                    log_action(selected_table, selected_pk, "UPDATE", user, f"تعديل السجل {selected_pk}")
                    st.markdown('<div class="success-box">✅ تم التعديل بنجاح!</div>', unsafe_allow_html=True)


# ─────────────────────────────────────────────
# 📜 سجل العمليات
# ─────────────────────────────────────────────
elif menu == "📜 سجل العمليات":
    st.markdown("# 📜 سجل العمليات (Logs)")
    st.markdown("كل عملية على أي جدول تُسجَّل هنا تلقائياً")
    st.markdown("---")

    conn  = get_conn()
    tab1, tab2, tab3 = st.tabs(["📋 كل العمليات", "🔍 حسب الجدول", "👤 حسب المستخدم"])

    with tab1:
        df = pd.read_sql("SELECT * FROM _lifecycle_logs ORDER BY timestamp DESC", conn)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.info(f"إجمالي: {len(df)} عملية")

    with tab2:
        if tables:
            t  = st.selectbox("اختر الجدول", tables)
            df = pd.read_sql(f"SELECT * FROM _lifecycle_logs WHERE table_name=? ORDER BY timestamp DESC", conn, params=[t])
            st.dataframe(df, use_container_width=True, hide_index=True)

    with tab3:
        users = pd.read_sql("SELECT DISTINCT user FROM _lifecycle_logs", conn)['user'].tolist()
        if users:
            u  = st.selectbox("اختر المستخدم", users)
            df = pd.read_sql("SELECT * FROM _lifecycle_logs WHERE user=? ORDER BY timestamp DESC", conn, params=[u])
            st.dataframe(df, use_container_width=True, hide_index=True)

    conn.close()


# ─────────────────────────────────────────────
# 📈 التقارير
# ─────────────────────────────────────────────
elif menu == "📈 التقارير":
    st.markdown("# 📈 التقارير والإحصائيات")
    st.markdown("---")

    conn = get_conn()
    c1, c2 = st.columns(2)

    with c1:
        st.markdown('<div class="section-title">📊 العمليات حسب النوع</div>', unsafe_allow_html=True)
        df = pd.read_sql("SELECT action as العملية, COUNT(*) as العدد FROM _lifecycle_logs GROUP BY action ORDER BY العدد DESC", conn)
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.bar_chart(df.set_index('العملية'))

    with c2:
        st.markdown('<div class="section-title">👤 أكثر المستخدمين نشاطاً</div>', unsafe_allow_html=True)
        df = pd.read_sql("SELECT user as المستخدم, COUNT(*) as العمليات FROM _lifecycle_logs GROUP BY user ORDER BY العمليات DESC LIMIT 10", conn)
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.bar_chart(df.set_index('المستخدم'))

    st.markdown("---")
    st.markdown('<div class="section-title">🔍 دورة حياة سجل محدد</div>', unsafe_allow_html=True)
    if tables:
        t      = st.selectbox("الجدول", tables)
        row_id = st.text_input("رقم السجل")
        if st.button("عرض دورة الحياة 🔍"):
            df = pd.read_sql("SELECT * FROM _lifecycle_logs WHERE table_name=? AND row_id=? ORDER BY timestamp ASC", conn, params=[t, row_id])
            if df.empty:
                st.warning("لا توجد عمليات لهذا السجل")
            else:
                st.info(f"📄 الجدول: {t} | السجل: {row_id} | إجمالي العمليات: {len(df)}")
                st.dataframe(df, use_container_width=True, hide_index=True)
                st.markdown("#### 📅 Timeline")
                icons = {"CREATE":"🟢","UPDATE":"🔵","DELETE":"🔴","ARCHIVE":"🟡","RESTORE":"🟣"}
                for _, row in df.iterrows():
                    icon = icons.get(row['action'], "⚪")
                    st.markdown(f"{icon} **{row['action']}** — {row['timestamp']} — بواسطة: **{row['user']}** — {row['details']}")

    conn.close()


# ─────────────────────────────────────────────
# 🔔 التنبيهات
# ─────────────────────────────────────────────
elif menu == "🔔 التنبيهات":
    st.markdown("# 🔔 التنبيهات")
    st.markdown("---")

    conn = get_conn()

    never_updated = pd.read_sql("""
        SELECT table_name as الجدول, row_id as السجل
        FROM _lifecycle_logs WHERE action='CREATE'
        AND row_id NOT IN (SELECT row_id FROM _lifecycle_logs WHERE action='UPDATE')
    """, conn)

    deleted = pd.read_sql("""
        SELECT table_name as الجدول, row_id as السجل, user as المستخدم, timestamp as الوقت
        FROM _lifecycle_logs WHERE action='DELETE' ORDER BY timestamp DESC
    """, conn)

    high_activity = pd.read_sql("""
        SELECT table_name as الجدول, row_id as السجل, COUNT(*) as عدد_التعديلات
        FROM _lifecycle_logs WHERE action='UPDATE'
        GROUP BY table_name, row_id HAVING COUNT(*) >= 3
        ORDER BY عدد_التعديلات DESC
    """, conn)

    c1,c2,c3 = st.columns(3)
    c1.markdown(f'<div class="metric-card"><div class="metric-number" style="color:#ffaa00">{len(never_updated)}</div><div class="metric-label">⚠️ بدون تعديل</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="metric-card"><div class="metric-number" style="color:#ff4444">{len(deleted)}</div><div class="metric-label">🗑️ محذوفة</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="metric-card"><div class="metric-number" style="color:#00ff88">{len(high_activity)}</div><div class="metric-label">🔥 نشاط عالي</div></div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown('<div class="section-title">⚠️ سجلات لم تُعدَّل منذ إنشائها</div>', unsafe_allow_html=True)
    if never_updated.empty:
        st.markdown('<div class="success-box">✅ كل السجلات تم تعديلها</div>', unsafe_allow_html=True)
    else:
        st.dataframe(never_updated, use_container_width=True, hide_index=True)

    st.markdown('<div class="section-title">🗑️ السجلات المحذوفة</div>', unsafe_allow_html=True)
    if deleted.empty:
        st.markdown('<div class="success-box">✅ لا توجد سجلات محذوفة</div>', unsafe_allow_html=True)
    else:
        st.dataframe(deleted, use_container_width=True, hide_index=True)

    st.markdown('<div class="section-title">🔥 سجلات ذات نشاط عالي</div>', unsafe_allow_html=True)
    if high_activity.empty:
        st.info("لا توجد سجلات بـ 3+ تعديلات")
    else:
        st.dataframe(high_activity, use_container_width=True, hide_index=True)

    conn.close()
