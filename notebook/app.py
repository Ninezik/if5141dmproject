import re
import urllib.parse
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer, util
import streamlit as st
import torch

st.set_page_config(page_title="DBLP Talent & Headhunter Finder", layout="wide")

# --- KONFIGURASI PATH DATASET & EMBEDDING ---
DATA_PATH = r"D:\lpdp\berkas itb\SEMESTER 1\if5141dmproject\data\dblp_194k_title.parquet"
EMB_PATH = r"D:\lpdp\berkas itb\SEMESTER 1\if5141dmproject\data\dblp_194k_minilm_emb.pt"


@st.cache_resource(show_spinner="Menyiapkan mesin pencari talenta DBLP...")
def load_resources():
    try:
        model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
    except Exception:
        model = SentenceTransformer("all-MiniLM-L6-v2")

    df = pd.read_parquet(DATA_PATH)
    corpus_embeddings = torch.load(EMB_PATH, map_location="cpu", mmap=True).float()
    return model, corpus_embeddings, df


model, corpus_embeddings, df = load_resources()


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
    prompt: str,
    pool_papers: int = 80,
    top_k: int = 10,
    min_sim: float = 0.52,
    seniority_filter: str = "Semua Level",
    only_recent: bool = False,
):
    query_emb = model.encode(prompt, convert_to_tensor=True, normalize_embeddings=True).cpu()
    scores = util.cos_sim(query_emb, corpus_embeddings)[0].numpy()

    top_indices = np.argsort(-scores)[:pool_papers]
    df_pool = df.iloc[top_indices].copy()
    df_pool["sim_score"] = scores[top_indices]
    df_pool = df_pool[df_pool["sim_score"] >= min_sim]

    if only_recent:
        df_pool = df_pool[pd.to_numeric(df_pool["year"], errors="coerce") >= 2023]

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


# --- SIDEBAR FILTER REKRUTMEN ---
with st.sidebar:
    st.header("Filter Sourcing")
    seniority = st.selectbox(
        "Target Level Kandidat:",
        [
            "Semua Level",
            "Principal / Tech Lead (Last Author)",
            "Hands-on Builder (First Author)",
            "Core Contributor (Co-Author)",
        ],
    )
    # only_recent = st.checkbox("Hanya talenta aktif (Publikasi ≥ 2023)", value=True)
    top_k = st.slider("Jumlah Kandidat Ditampilkan:", 5, 25, 10)
    min_sim = (
        st.slider(
            "Threshold Kemiripan Topik (%):",
            min_value=40,
            max_value=75,
            value=52,
            help=(
                "Batas minimal skor kemiripan semantik murni (Topic Match) antara prompt "
                "dan judul publikasi. Publikasi di bawah ambang ini akan disaring keluar."
            ),
        )
        / 100.0
    )

# --- HEADER & INPUT PENCARIAN ---
st.title("Talent computer science")
# st.caption("Identifikasi & Pemeringkatan Kandidat Pakar Siap Rekrut Berbasis Portofolio Publikasi")

prompt = st.text_input(
    "Deskripsikan keahlian teknis / posisi yang dicari:",
    value="lstm",
    placeholder="Contoh: multi-agent llm orchestration, spatial clustering logistics...",
)

if st.button("Cari Kandidat Pakar", type="primary"):
    if not prompt.strip():
        st.warning("Masukkan deskripsi keahlian terlebih dahulu.")
    else:
        with st.spinner("Memindai 194.000 publikasi & menyusun profil kandidat..."):
            df_candidates = source_candidates(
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
                "Coba turunkan ambang kemiripan topik di sidebar atau nonaktifkan filter tahun."
            )
        else:
            # 1. Telemetry Bar Ringkasan Bisnis
            top_venue = (
                df_candidates["venues"].str.split(", ").explode().value_counts().index[0]
            )
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Kandidat Terpilih", f"{len(df_candidates)} Talenta")
            m2.metric("Fit Score Tertinggi", f"{df_candidates['match_score'].max()*100:.1f}%")
            m3.metric("Topic Match Tertinggi", f"{df_candidates['topic_match'].max()*100:.1f}%")
            # m4.metric("Top Scouting Venue", top_venue)

            # 2. Tombol Export CSV untuk CRM Headhunter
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
            st.download_button(
                label="Unduh Shortlist Kandidat (CSV)",
                data=export_df.to_csv(index=False).encode("utf-8"),
                file_name="shortlist_kandidat_pakar.csv",
                mime="text/csv",
            )

            # st.divider()

            # 3. Kartu Profil Kandidat
            for idx, row in df_candidates.iterrows():
                encoded_name = urllib.parse.quote_plus(row["candidate_name"])
                scholar_url = f"https://scholar.google.com/scholar?q=author:%22{encoded_name}%22"
                linkedin_url = f"https://www.linkedin.com/search/results/people/?keywords={encoded_name}"
                bonus_pts = max((row["match_score"] - row["topic_match"]) * 100, 0.0)

                with st.container(border=True):
                    col_main, col_score = st.columns([4.2, 1.3])

                    with col_main:
                        # Identitas & Badge Nilai Jual
                        st.markdown(f"### #{idx + 1} {row['candidate_name']}")
                        st.markdown(
                            f"**Level:** `{row['dominant_role']}` &nbsp;•&nbsp; "
                            f"**Kredibilitas:** `Rank {row['top_ranks']}` &nbsp;•&nbsp; "
                            f"**Portofolio:** `{row['paper_count']} riset relevan` &nbsp;•&nbsp; "
                            f"**Status:** `Aktif {row['latest_year']}`"
                        )

                        # 1 Karya Andalan (Flagship Work) untuk bahan pitching ke klien
                        st.markdown(
                            f"**Karya Andalan:** *{row['top_paper_title']}* "
                            f"(`{row['top_paper_venue']} {row['top_paper_year']}`)"
                        )

                        # Jejaring Kolaborator & Tautan Pencarian Cepat
                        st.markdown(
                            f"**Jejaring Kolaborator (Referral):** {row['co_authors']} &nbsp;|&nbsp; "
                            f"[Cari di LinkedIn]({linkedin_url}) • [Cari di Google Scholar]({scholar_url})"
                        )

                        # Detail Riwayat & Template Outreach Tersembunyi
                        with st.expander("Detail Bukti Riset & Draf Pesan Outreach"):
                            st.markdown("**Rekam Jejak Publikasi Relevan:**")
                            for p in row["portfolio"]:
                                st.markdown(
                                    f"- **{p['title']}** ({p['venue']} {p['year']} | Rank: `{p['rank']}`) "
                                    f"— *{p['role']}* (`Topic Match: {p['sim_score']*100:.1f}%`)"
                                )

                            st.markdown("**Draf Pesan Outreach Siap Kirim:**")
                            outreach_msg = (
                                f"Hi {row['candidate_name']},\n\n"
                                f"Saya sangat terkesan dengan karya Anda berjudul \"{row['top_paper_title']}\". "
                                f"Saat ini kami sedang membantu klien teknologi mencari pakar di bidang {prompt}. "
                                f"Apakah Anda terbuka untuk diskusi singkat minggu ini?"
                            )
                            st.code(outreach_msg, language="text")

                    with col_score:
                        st.metric(
                            label="Fit Score",
                            value=f"{row['match_score']*100:.1f}%",
                            # delta=f"+{bonus_pts:.1f}% bonus profil",
                            help=(
                                "Skor gabungan untuk keputusan rekrutmen: "
                                "Topic Match + Bonus Volume Riset, Kebaruan Tahun, & Tier Venue."
                            ),
                        )
                        st.markdown(
                            f"**Topic Match:** `{row['topic_match']*100:.1f}%`  \n",
                            # f"<span style='font-size:0.8em; color:gray;'>(Ambang filter: ≥ {min_sim*100:.0f}%)</span>",
                            unsafe_allow_html=True,
                        )