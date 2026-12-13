import re
import urllib.parse
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import torch
from sentence_transformers import SentenceTransformer, util
from sklearn.feature_extraction.text import CountVectorizer

st.set_page_config(
    page_title="Expert Finder & Trend Intelligence Suite",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

TREND_DATA_PATH = r"data\dblp_2024_2025_ranked.parquet"
EXPERT_DATA_PATH = r"data\dblp_194k_title.parquet"
EMB_PATH = r"data\dblp_194k_minilm_emb.pt"


@st.cache_data(show_spinner="Memuat 194k+ data publikasi DBLP (Trend)...")
def load_trend_data(path: str) -> pd.DataFrame:
    df = pd.read_parquet(path)
    df["mdate"] = pd.to_datetime(df["mdate"], errors="coerce")
    df["year_month"] = df["mdate"].dt.to_period("M").astype(str)
    df["average_rating_num"] = pd.to_numeric(df["average_rating"], errors="coerce")
    df["rank"] = df["rank"].fillna("Unranked").astype(str)
    df["venue"] = df["venue"].fillna("Unknown").astype(str)
    return df

@st.cache_data(show_spinner="Mengekstrak tren topik riset 2024 vs 2025...")
def extract_topic_trends(df_subset: pd.DataFrame, top_n: int = 25) -> pd.DataFrame:
    if df_subset.empty:
        return pd.DataFrame()

    custom_stop = list(CountVectorizer(stop_words="english").get_stop_words()) + [
        "using", "based", "approach", "method", "methods", "analysis", "study",
        "model", "models", "framework", "system", "systems", "data", "learning",
        "neural", "network", "networks", "new", "novel", "efficient", "improved"
    ]

    vec = CountVectorizer(
        ngram_range=(2, 3),
        stop_words=custom_stop,
        max_features=300,
        min_df=15
    )

    try:
        X = vec.fit_transform(df_subset["title"].fillna(""))
    except ValueError:
        return pd.DataFrame()

    terms = np.array(vec.get_feature_names_out())
    years = df_subset["year"].values

    mask_2024 = (years == 2024)
    mask_2025 = (years == 2025)

    counts_2024 = np.asarray(X[mask_2024].sum(axis=0)).ravel()
    counts_2025 = np.asarray(X[mask_2025].sum(axis=0)).ravel()

    trend_df = pd.DataFrame({
        "Topic": [t.title() for t in terms],
        "Raw_Term": terms,
        "Count_2024": counts_2024,
        "Count_2025": counts_2025,
        "Total_Papers": counts_2024 + counts_2025
    })

    trend_df["Growth_Pct"] = ((trend_df["Count_2025"] - trend_df["Count_2024"]) / (trend_df["Count_2024"] + 5)) * 100
    trend_df["Momentum_Score"] = (
        (trend_df["Growth_Pct"].clip(lower=0) / (trend_df["Growth_Pct"].max() + 1e-5)) * 60 +
        (trend_df["Total_Papers"] / (trend_df["Total_Papers"].max() + 1e-5)) * 40
    ).round(1)

    trend_df = trend_df.sort_values(by=["Growth_Pct", "Total_Papers"], ascending=False).head(top_n)
    return trend_df.reset_index(drop=True)

@st.cache_resource(show_spinner="Menyiapkan mesin pencari talenta DBLP (MiniLM)...")
def load_expert_resources():
    try:
        model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
    except Exception:
        model = SentenceTransformer("all-MiniLM-L6-v2")

    df_exp = pd.read_parquet(EXPERT_DATA_PATH)
    corpus_embeddings = torch.load(EMB_PATH, map_location="cpu", mmap=True).float()
    return model, corpus_embeddings, df_exp

# Helper Functions untuk Expert Finder
def parse_authors(val):
    if isinstance(val, (list, tuple, np.ndarray)):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str):
        val = val.strip()
        if val.startswith("[") and val.endswith("]"):
            matches = re.findall(r"['\"](.*?)['\"]", val)
            if matches:
                return [m.strip() for m in matches if m.strip()]
            return [x.strip() for x in val[1:-1].split(",") if x.strip()]
    return [str(val).strip()] if pd.notna(val) else []

def get_rank_bonus(rank_series):
    if rank_series is None:
        return 0.0
    ranks = rank_series.fillna("").astype(str).str.upper().tolist()
    if any("A*" in r for r in ranks):
        return 0.03
    if any(r == "A" or r.startswith("A ") for r in ranks):
        return 0.02
    if any(r == "B" or r.startswith("B ") for r in ranks):
        return 0.01
    return 0.0

def source_candidates(
    model,
    corpus_embeddings,
    df_source: pd.DataFrame,
    prompt: str,
    pool_papers: int = 80,
    top_k: int = 10,
    min_sim: float = 0.52,
    seniority_filter: str = "Semua Level",
    # only_recent: bool = False,
):
    query_emb = model.encode(prompt, convert_to_tensor=True, normalize_embeddings=True).cpu()
    scores = util.cos_sim(query_emb, corpus_embeddings)[0].numpy()

    top_indices = np.argsort(-scores)[:pool_papers]
    df_pool = df_source.iloc[top_indices].copy()
    df_pool["sim_score"] = scores[top_indices]
    df_pool = df_pool[df_pool["sim_score"] >= min_sim]

    # if only_recent:
    #     df_pool = df_pool[pd.to_numeric(df_pool["year"], errors="coerce") >= 2023]

    if df_pool.empty:
        return pd.DataFrame()

    has_rank = "rank" in df_pool.columns
    records = []

    for _, row in df_pool.iterrows():
        authors = parse_authors(row["authors"])
        total = len(authors)
        for idx, author in enumerate(authors):
            if total == 1 or idx == 0:
                role = "Hands-on Builder (First Author)"
            elif idx == total - 1:
                role = "Principal / Tech Lead (Last Author)"
            else:
                role = "Core Contributor (Co-Author)"

            co_authors = [a for a in authors if a != author]
            records.append({
                "author_name": author,
                "role": role,
                "title": row["title"],
                "venue": row.get("venue", "-"),
                "year": row.get("year", "-"),
                "rank": row["rank"] if has_rank else "-",
                "sim_score": float(row["sim_score"]),
                "co_authors": co_authors,
            })

    df_exp = pd.DataFrame(records)
    if seniority_filter != "Semua Level":
        df_exp = df_exp[df_exp["role"] == seniority_filter]

    if df_exp.empty:
        return pd.DataFrame()

    role_priority = {
        "Principal / Tech Lead (Last Author)": 1,
        "Hands-on Builder (First Author)": 2,
        "Core Contributor (Co-Author)": 3,
    }

    candidates = []
    for author, group in df_exp.groupby("author_name"):
        g_sorted = group.sort_values(by="sim_score", ascending=False)
        max_sim = float(g_sorted["sim_score"].max())
        paper_count = len(g_sorted)
        years_num = pd.to_numeric(g_sorted["year"], errors="coerce").dropna()
        latest_year = int(years_num.max()) if not years_num.empty else 0

        volume_bonus = min((paper_count - 1) * 0.04, 0.12)
        recency_bonus = 0.03 if latest_year >= 2024 else 0.0
        rank_bonus = get_rank_bonus(g_sorted["rank"]) if has_rank else 0.0

        match_score = round(min(max_sim + volume_bonus + recency_bonus + rank_bonus, 0.99), 4)
        dominant_role = g_sorted["role"].mode()[0]
        best_role_rank = min(role_priority.get(r, 99) for r in g_sorted["role"].unique())

        all_coauthors = []
        for ca_list in g_sorted["co_authors"]:
            all_coauthors.extend(ca_list)
        top_coauthors = (
            pd.Series(all_coauthors).value_counts().head(3).index.tolist()
            if all_coauthors
            else []
        )

        top_ranks = [
            str(r)
            for r in g_sorted["rank"].dropna().unique()
            if str(r).strip() and str(r) != "-"
        ]

        candidates.append({
            "candidate_name": author,
            "topic_match": round(max_sim, 4),
            "match_score": match_score,
            "dominant_role": dominant_role,
            "best_role_rank": best_role_rank,
            "paper_count": paper_count,
            "latest_year": latest_year,
            "venues": ", ".join(g_sorted["venue"].dropna().unique()),
            "top_ranks": ", ".join(top_ranks) if top_ranks else "Unranked",
            "co_authors": ", ".join(top_coauthors) if top_coauthors else "-",
            "top_paper_title": g_sorted.iloc[0]["title"],
            "top_paper_venue": g_sorted.iloc[0]["venue"],
            "top_paper_year": g_sorted.iloc[0]["year"],
            "portfolio": g_sorted[["title", "venue", "year", "rank", "role", "sim_score"]]
            .head(5)
            .to_dict("records"),
        })

    df_res = pd.DataFrame(candidates).sort_values(
        by=["match_score", "topic_match", "paper_count", "latest_year", "best_role_rank"],
        ascending=[False, False, False, False, True],
    )
    return df_res.head(top_k).reset_index(drop=True)

# Load Data Utama
model_emb, corpus_embeddings, df_expert = load_expert_resources()
df_trend = load_trend_data(TREND_DATA_PATH)


with st.sidebar:
    st.markdown("## Research Intelligence")
    # st.caption("DBLP Talent Scouting & Trend Analytics Suite")

    plan = st.radio(
        "Subscription Plan",
        ["Pro Annual", "Free Tier"],
        horizontal=True
    )

    if plan == "Pro Annual":
        st.success("**Premium Member** — Pro Annual (Full Access)")
    else:
        st.info("**Free Member** — Upgrade ke Pro untuk Deep-Dive & Export")

    # st.divider()

    # Filter Khusus Tab 1: Expert Finder
    with st.expander("🎯 Filter: Expert Finder", expanded=True):
        seniority = st.selectbox(
            "Target Level Kandidat:",
            [
                "Semua Level",
                "Principal / Tech Lead (Last Author)",
                "Hands-on Builder (First Author)",
                "Core Contributor (Co-Author)",
            ],
        )
        # only_recent = st.checkbox("Hanya talenta aktif (Publikasi ≥ 2023)", value=False)
        top_k = st.slider("Jumlah Kandidat Ditampilkan:", 5, 25, 10)
        min_sim = (
            st.slider(
                "Threshold Kemiripan Topik (%):",
                min_value=40,
                max_value=75,
                value=52,
                help="Batas minimal skor kemiripan semantik (Topic Match) antara prompt dan judul publikasi.",
            )
            / 100.0
        )

    # Filter Khusus Tab 2: Trend Intelligence
    with st.expander("📈 Filter: Trend Intelligence", expanded=True):
        all_ranks = sorted(df_trend["rank"].unique().tolist())
        default_ranks = [r for r in ["A*", "A", "B", "National: USA"] if r in all_ranks] or all_ranks[:4]
        selected_ranks = st.multiselect("Conference Rank (ICORE2026)", all_ranks, default=default_ranks)
        selected_years = st.multiselect("Publication Year", [2024, 2025], default=[2024, 2025])
        min_growth = st.slider("Minimum YoY Growth (%)", min_value=-50, max_value=200, value=10, step=10)
        top_venues = df_trend["venue"].value_counts().head(50).index.tolist()
        selected_venues = st.multiselect("Specific Venues (Optional)", top_venues, default=[])


tab_expert, tab_trend = st.tabs(["Expert Finder", "Trend Intelligence"])

# =========================================================
# TAB 1: EXPERT FINDER
# =========================================================
with tab_expert:
    st.title("Expert Finder")
    st.caption("Identifikasi & pemeringkatan kandidat pakar berbasis semantic similarity (MiniLM) & portofolio publikasi DBLP")

    prompt = st.text_input(
        "Deskripsikan keahlian teknis / posisi yang dicari:",
        value="lstm",
        placeholder="Contoh: multi-agent llm orchestration, spatial clustering logistics...",
        key="expert_prompt_input"
    )

    if st.button("Cari Kandidat Pakar", type="primary", key="btn_search_expert"):
        if not prompt.strip():
            st.warning("Masukkan deskripsi keahlian terlebih dahulu.")
        else:
            with st.spinner("Memindai 194.000 publikasi & menyusun profil kandidat..."):
                df_candidates = source_candidates(
                    model=model_emb,
                    corpus_embeddings=corpus_embeddings,
                    df_source=df_expert,
                    prompt=prompt,
                    pool_papers=80,
                    top_k=top_k,
                    min_sim=min_sim,
                    seniority_filter=seniority,
                    # only_recent=only_recent,
                )

            if df_candidates.empty:
                st.info(
                    f"Tidak ditemukan kandidat dengan Topic Match ≥ {min_sim*100:.0f}%. "
                    "Coba turunkan ambang kemiripan topik di sidebar."
                )
            else:
                top_venue = (
                    df_candidates["venues"].str.split(", ").explode().value_counts().index[0]
                )
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Kandidat Terpilih", f"{len(df_candidates)} Talenta", border=True)
                m2.metric("Fit Score Tertinggi", f"{df_candidates['match_score'].max()*100:.1f}%", border=True)
                m3.metric("Topic Match Tertinggi", f"{df_candidates['topic_match'].max()*100:.1f}%", border=True)
                m4.metric("Top Scouting Venue", top_venue, border=True)

                export_df = df_candidates[[
                    "candidate_name",
                    "match_score",
                    "topic_match",
                    "dominant_role",
                    "paper_count",
                    "latest_year",
                    "venues",
                    "top_ranks",
                    "co_authors",
                    "top_paper_title",
                ]]

                if plan == "Pro Annual":
                    st.download_button(
                        label="⬇️ Unduh Shortlist Kandidat (CSV)",
                        data=export_df.to_csv(index=False).encode("utf-8"),
                        file_name="shortlist_kandidat_pakar.csv",
                        mime="text/csv",
                    )
                else:
                    st.info("🔒 **Free Tier:** Ekspor shortlist kandidat ke CSV tersedia di paket **Pro Annual**.")

                display_candidates = df_candidates if plan == "Pro Annual" else df_candidates.head(3)
                if plan == "Free Tier" and len(df_candidates) > 3:
                    st.caption("Menampilkan 3 kandidat teratas pada Free Tier. Aktifkan **Pro Annual** di sidebar untuk membuka seluruh hasil.")

                for idx, row in display_candidates.iterrows():
                    encoded_name = urllib.parse.quote_plus(row["candidate_name"])
                    scholar_url = f"https://scholar.google.com/scholar?q=author:%22{encoded_name}%22"
                    linkedin_url = f"https://www.linkedin.com/search/results/people/?keywords={encoded_name}"

                    with st.container(border=True):
                        col_main, col_score = st.columns([4.2, 1.3])

                        with col_main:
                            st.markdown(f"### #{idx + 1} {row['candidate_name']}")
                            st.markdown(
                                f"**Level:** `{row['dominant_role']}` &nbsp;•&nbsp; "
                                f"**Kredibilitas:** `Rank {row['top_ranks']}` &nbsp;•&nbsp; "
                                f"**Portofolio:** `{row['paper_count']} riset relevan` &nbsp;•&nbsp; "
                                f"**Status:** `Aktif {row['latest_year']}`"
                            )

                            st.markdown(
                                f"**Karya Andalan:** *{row['top_paper_title']}* "
                                f"(`{row['top_paper_venue']} {row['top_paper_year']}`)"
                            )

                            st.markdown(
                                f"**Jejaring Kolaborator (Referral):** {row['co_authors']} &nbsp;|&nbsp; "
                                f"[Cari di LinkedIn]({linkedin_url}) • [Cari di Google Scholar]({scholar_url})"
                            )

                            with st.expander("Detail Bukti Riset & Draf Pesan Outreach"):
                                st.markdown("**Rekam Jejak Publikasi Relevan:**")
                                for p in row["portfolio"]:
                                    st.markdown(
                                        f"- **{p['title']}** ({p['venue']} {p['year']} | Rank: `{p['rank']}`) "
                                        f"— *{p['role']}* (`Topic Match: {p['sim_score']*100:.1f}%`)"
                                    )

                                if plan == "Pro Annual":
                                    st.markdown("**Draf Pesan Outreach Siap Kirim:**")
                                    outreach_msg = (
                                        f"Hi {row['candidate_name']},\n\n"
                                        f"Saya sangat terkesan dengan karya Anda berjudul \"{row['top_paper_title']}\". "
                                        f"Saat ini kami sedang membantu klien teknologi mencari pakar di bidang {prompt}. "
                                        f"Apakah Anda terbuka untuk diskusi singkat minggu ini?"
                                    )
                                    st.code(outreach_msg, language="text")
                                else:
                                    st.info("🔒 Draf pesan outreach otomatis & kontak lengkap tersedia pada **Pro Annual**.")

                        with col_score:
                            st.metric(
                                label="Fit Score",
                                value=f"{row['match_score']*100:.1f}%",
                                border=True,
                                help="Skor gabungan: Topic Match + Bonus Volume Riset, Kebaruan Tahun, & Tier Venue."
                            )
                            st.markdown(f"**Topic Match:** `{row['topic_match']*100:.1f}%`")

# =========================================================
# TAB 2: TREND INTELLIGENCE
# =========================================================
with tab_trend:
    filtered_df = df_trend[
        (df_trend["rank"].isin(selected_ranks if selected_ranks else all_ranks)) &
        (df_trend["year"].isin(selected_years if selected_years else [2024, 2025]))
    ]
    if selected_venues:
        filtered_df = filtered_df[filtered_df["venue"].isin(selected_venues)]

    nav_subpage = st.segmented_control(
        "Tampilan Trend Intelligence:",
        ["Main Dashboard", "Rising Topics Explorer", "Subscription & Billing"],
        default="Main Dashboard",
        label_visibility="collapsed"
    )

    if nav_subpage == "Main Dashboard":
        st.title("Trend Intelligence Dashboard")
        st.caption(f"Real-time DBLP conference trend forecasting (2024–2025) — Subscription: **{plan}**")

        trends_df = extract_topic_trends(filtered_df, top_n=25)
        if not trends_df.empty:
            trends_filtered = trends_df[trends_df["Growth_Pct"] >= min_growth].reset_index(drop=True)
        else:
            trends_filtered = pd.DataFrame()

        # ROW 1: 4 KPI CARDS
        col1, col2, col3, col4 = st.columns(4)
        monthly_counts = filtered_df.groupby("year_month").size().sort_index().tail(12).tolist()

        with col1:
            if not trends_filtered.empty:
                top_topic = trends_filtered.iloc[0]["Topic"]
                top_growth = f"+{trends_filtered.iloc[0]['Growth_Pct']:.1f}%"
            else:
                top_topic, top_growth = "N/A", "0%"
            st.metric(
                label="Top Exploding Research Topic",
                value=top_topic,
                delta=top_growth,
                chart_data=monthly_counts,
                chart_type="line",
                border=True
            )

        with col2:
            avg_vel = trends_filtered["Growth_Pct"].mean() if not trends_filtered.empty else 0.0
            vel_label = "High" if avg_vel > 30 else ("Moderate" if avg_vel > 0 else "Slow")
            st.metric(
                label="Average Topic Velocity",
                value=f"{vel_label} (+{avg_vel:.1f}%)",
                delta="YoY 2024 → 2025",
                chart_data=monthly_counts,
                chart_type="line",
                border=True
            )

        with col3:
            st.metric(
                label="Total Tracked Papers",
                value=f"{len(filtered_df):,}",
                delta=f"{filtered_df['venue'].nunique():,} Unique Venues",
                chart_data=monthly_counts,
                chart_type="area",
                border=True
            )

        with col4:
            avg_rating = filtered_df["average_rating_num"].mean()
            rating_str = f"{avg_rating:.2f} / 5.0" if pd.notna(avg_rating) else "N/A"
            st.metric(
                label="Avg Venue Quality Rating",
                value=rating_str,
                delta="ICORE2026 Indexed",
                chart_data=monthly_counts,
                chart_type="line",
                border=True
            )

        st.markdown("<br>", unsafe_allow_html=True)

        # ROW 2: TRAJECTORY LINE CHART
        with st.container(border=True):
            st.subheader("Trending Topics Volume Trajectory (2024 – 2025)")

            if not trends_filtered.empty:
                max_topics = 5 if plan == "Pro Annual" else 2
                if plan == "Free Tier":
                    st.info("🔒 **Free Tier:** Menampilkan maksimal 2 topik perbandingan. Ubah ke **Pro Annual** di sidebar untuk membandingkan hingga 5 topik sekaligus.")

                top_terms = trends_filtered.head(max_topics)
                traj_records = []

                temp_df = filtered_df.dropna(subset=["mdate"]).copy()
                temp_df["quarter"] = temp_df["mdate"].dt.to_period("Q").astype(str)
                quarters = sorted(temp_df["quarter"].unique())

                for _, row in top_terms.iterrows():
                    term = row["Raw_Term"]
                    label = row["Topic"]
                    matches = temp_df[temp_df["title"].str.lower().str.contains(term, regex=False)]
                    q_counts = matches.groupby("quarter").size().reindex(quarters, fill_value=0)
                    for q, cnt in q_counts.items():
                        traj_records.append({"Quarter": q, "Topic": label, "Papers": cnt})

                traj_df = pd.DataFrame(traj_records)

                fig_line = px.line(
                    traj_df,
                    x="Quarter",
                    y="Papers",
                    color="Topic",
                    markers=True,
                    line_shape="spline",
                    color_discrete_sequence=px.colors.qualitative.Vivid
                )
                fig_line.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    height=350,
                    margin=dict(l=20, r=20, t=20, b=20),
                    legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.02),
                    xaxis=dict(showgrid=False, title=""),
                    yaxis=dict(gridcolor="rgba(128,128,128,0.2)", title="Jumlah Publikasi")
                )
                st.plotly_chart(fig_line, use_container_width=True)
            else:
                st.warning("Tidak ada topik yang memenuhi threshold filter saat ini.")

        # ROW 3: TOP RISING STARS TABLE & CATEGORY BUBBLE CLUSTERS
        left_col, right_col = st.columns([1.3, 1])

        with left_col:
            with st.container(border=True):
                st.subheader("Top Rising Stars (Fastest YoY Growth)")
                if not trends_filtered.empty:
                    display_limit = 10 if plan == "Pro Annual" else 5
                    table_df = trends_filtered.head(display_limit)[
                        ["Topic", "Count_2024", "Count_2025", "Growth_Pct", "Momentum_Score"]
                    ].copy()
                    table_df.insert(0, "Rank", range(1, len(table_df) + 1))
                    table_df["Growth_Pct"] = table_df["Growth_Pct"].map(lambda x: f"+{x:.1f}%")
                    table_df["Momentum_Score"] = table_df["Momentum_Score"].map(lambda x: f"{x:.0f}%")

                    st.dataframe(
                        table_df,
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "Rank": st.column_config.NumberColumn("Rank", width="small"),
                            "Topic": st.column_config.TextColumn("Research Topic"),
                            "Count_2024": st.column_config.NumberColumn("2024"),
                            "Count_2025": st.column_config.NumberColumn("2025"),
                            "Growth_Pct": st.column_config.TextColumn("YoY Growth"),
                            "Momentum_Score": st.column_config.TextColumn("Momentum"),
                        }
                    )

        with right_col:
            with st.container(border=True):
                st.subheader("Topic Momentum Clusters")
                if not trends_filtered.empty:
                    bubble_df = trends_filtered.head(8).copy()
                    angles = np.linspace(0, 2 * np.pi, len(bubble_df), endpoint=False)
                    bubble_df["x"] = np.cos(angles) * (1.2 - bubble_df["Momentum_Score"] / 150)
                    bubble_df["y"] = np.sin(angles) * (1.2 - bubble_df["Momentum_Score"] / 150)

                    fig_bubble = px.scatter(
                        bubble_df,
                        x="x",
                        y="y",
                        size="Total_Papers",
                        color="Topic",
                        text="Topic",
                        size_max=65,
                        color_discrete_sequence=px.colors.qualitative.Pastel
                    )
                    fig_bubble.update_traces(
                        textposition="middle center",
                        textfont=dict(size=10, color="#1F2328", family="Arial Black"),
                        marker=dict(opacity=0.9, line=dict(width=1.5, color="#FFFFFF"))
                    )
                    fig_bubble.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        height=370,
                        showlegend=False,
                        margin=dict(l=10, r=10, t=10, b=10),
                        xaxis=dict(visible=False, range=[-1.8, 1.8]),
                        yaxis=dict(visible=False, range=[-1.8, 1.8])
                    )
                    st.plotly_chart(fig_bubble, use_container_width=True)

    elif nav_subpage == "Rising Topics Explorer":
        st.title("Topic Deep-Dive & Paper Explorer")
        if plan != "Pro Annual":
            st.warning("🔒 Fitur pencarian detail paper dan ekspor dataset khusus untuk **Pro Annual**.")
        else:
            keyword_query = st.text_input("Cari kata kunci riset di judul DBLP (contoh: agentic, retrieval, multimodal):", "large language")
            if keyword_query:
                matched_papers = filtered_df[
                    filtered_df["title"].str.lower().str.contains(keyword_query.lower(), regex=False)
                ]
                st.write(f"Ditemukan **{len(matched_papers):,}** publikasi yang cocok.")
                st.dataframe(
                    matched_papers[["year", "venue", "rank", "average_rating", "title", "authors"]].head(200),
                    use_container_width=True,
                    hide_index=True
                )
                csv_bytes = matched_papers.to_csv(index=False).encode("utf-8")
                st.download_button("⬇️ Download Hasil Filter (CSV)", csv_bytes, file_name="dblp_trend_export.csv", mime="text/csv")

    elif nav_subpage == "Subscription & Billing":
        st.title("Subscription Plans")
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown("### Free Tier — Rp 0 / bulan\n- Akses Main Dashboard dasar\n- Perbandingan maksimal 2 topik\n- Top 5 Rising Research Topics")
        with c2:
            with st.container(border=True):
                st.markdown("### Pro Annual — Rp 149.000 / bulan\n- Perbandingan hingga 5 topik sekaligus\n- Top 10+ Rising Stars & Momentum Score\n- Full Topic Deep-Dive & Ekspor CSV")