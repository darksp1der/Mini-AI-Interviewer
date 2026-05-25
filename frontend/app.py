import os
from datetime import datetime
from zoneinfo import ZoneInfo

import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="AI Interviewer", layout="wide")

API_URL = os.getenv("API_URL", "http://localhost:8000")


@st.cache_data(ttl=300)
def get_topics():
    return requests.get(f"{API_URL}/topics").json()


@st.cache_data(ttl=60)
def get_interview_topics():
    return requests.get(f"{API_URL}/interview/topics").json()


@st.cache_data(ttl=60)
def get_reports():
    r = requests.get(f"{API_URL}/reports")
    return r.json() if r.ok else []


st.title("AI Interviewer")

tab_admin, tab_candidate, tab_analysis = st.tabs(["Admin", "Interview", "Analysis"])

# ── Admin tab ────────────────────────────────────────────────────────────────
with tab_admin:
    if "token" not in st.session_state:
        res = requests.post(f"{API_URL}/session/")
        st.session_state["token"] = res.json()["token"]

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "generated" not in st.session_state:
        st.session_state.generated = False

    if "topic" not in st.session_state:
        st.session_state.topic = None

    if "a_pending" not in st.session_state:
        st.session_state.a_pending = None

    if not st.session_state.generated:
        selected_topic = st.selectbox("Choose a topic", list(get_topics().keys()))
        if st.button("Generate Questions"):
            resp = requests.post(
                f"{API_URL}/generate",
                params={
                    "token": st.session_state["token"],
                    "topic": selected_topic,
                    "topic_file": get_topics()[selected_topic],
                },
            )
            questions = resp.json().get("questions", [])
            content = "\n".join(f"- {q}" for q in questions)
            st.session_state.messages.append({"role": "assistant", "content": content})
            st.session_state.generated = True
            st.session_state.topic = selected_topic
            st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Phase 2: user message already rendered — now call the API
    if st.session_state.a_pending is not None:
        pending = st.session_state.a_pending
        st.session_state.a_pending = None
        resp = requests.post(
            f"{API_URL}/chat",
            params={"token": st.session_state["token"], "message": pending},
        )
        questions = resp.json().get("questions", [])
        content = "\n".join(f"- {q}" for q in questions)
        st.session_state.messages.append({"role": "assistant", "content": content})
        st.rerun()

    if st.session_state.generated:
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Save Questions"):
                resp = requests.post(
                    f"{API_URL}/save",
                    params={
                        "token": st.session_state["token"],
                        "topic": st.session_state.topic,
                    },
                )
                if resp.ok:
                    st.success(
                        f"Questions saved for topic: **{st.session_state.topic}**"
                    )
                else:
                    st.error("Failed to save questions.")
        with col2:
            if st.button("New Topic"):
                res = requests.post(f"{API_URL}/session/")
                st.session_state["token"] = res.json()["token"]
                st.session_state.messages = []
                st.session_state.generated = False
                st.session_state.topic = None
                st.rerun()

        if prompt := st.chat_input("Give feedback to refine the questions..."):
            # Phase 1: append user message and rerun immediately so it renders first
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.session_state.a_pending = prompt
            st.rerun()

# ── Interview tab ─────────────────────────────────────────────────────────────
with tab_candidate:
    if "i_token" not in st.session_state:
        res = requests.post(f"{API_URL}/session/")
        st.session_state["i_token"] = res.json()["token"]

    if "i_messages" not in st.session_state:
        st.session_state.i_messages = []

    if "i_started" not in st.session_state:
        st.session_state.i_started = False

    if "i_done" not in st.session_state:
        st.session_state.i_done = False

    if "i_topic" not in st.session_state:
        st.session_state.i_topic = None

    if "i_pending" not in st.session_state:
        st.session_state.i_pending = None

    if not st.session_state.i_started:
        topics = get_interview_topics()
        if not topics:
            st.warning(
                "No topics available yet. Ask the admin to save some questions first."
            )
        else:
            selected = st.selectbox(
                "Select interview topic", topics, key="i_topic_select"
            )
            if st.button("Start Interview"):
                resp = requests.post(
                    f"{API_URL}/interview/start",
                    params={"token": st.session_state["i_token"], "topic": selected},
                )
                opening = resp.json()["message"]
                st.session_state.i_messages.append(
                    {"role": "assistant", "content": opening}
                )
                st.session_state.i_started = True
                st.session_state.i_topic = selected
                st.rerun()

    for msg in st.session_state.i_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Phase 2: user message already rendered — now call the API
    if st.session_state.i_pending is not None:
        pending = st.session_state.i_pending
        st.session_state.i_pending = None
        resp = requests.post(
            f"{API_URL}/interview/chat",
            params={
                "token": st.session_state["i_token"],
                "topic": st.session_state.i_topic,
                "message": pending,
            },
        )
        data = resp.json()
        st.session_state.i_messages.append(
            {"role": "assistant", "content": data["message"]}
        )
        if data["done"]:
            st.session_state.i_done = True
        st.rerun()

    if st.session_state.i_started and not st.session_state.i_done:
        if st.button("Skip Question", key="i_skip"):
            resp = requests.post(
                f"{API_URL}/interview/chat",
                params={
                    "token": st.session_state["i_token"],
                    "topic": st.session_state.i_topic,
                    "message": "[SKIP]",
                },
            )
            data = resp.json()
            st.session_state.i_messages.append(
                {"role": "assistant", "content": data["message"]}
            )
            if data["done"]:
                st.session_state.i_done = True
            st.rerun()

        if prompt := st.chat_input("Your answer...", key="i_chat_input"):
            # Phase 1: append user message and rerun immediately so it renders first
            st.session_state.i_messages.append({"role": "user", "content": prompt})
            st.session_state.i_pending = prompt
            st.rerun()

    if st.session_state.i_done:
        st.success("Interview complete. Your answers have been saved.")
        if st.button("Start New Interview"):
            res = requests.post(f"{API_URL}/session/")
            st.session_state["i_token"] = res.json()["token"]
            st.session_state.i_messages = []
            st.session_state.i_started = False
            st.session_state.i_done = False
            st.session_state.i_topic = None
            st.session_state.i_pending = None
            st.rerun()

# ── Analysis tab ──────────────────────────────────────────────────────────────
with tab_analysis:
    if "analysis_result" not in st.session_state:
        st.session_state.analysis_result = None

    if st.button("Start Analysis"):
        with st.spinner("Running analysis across all interviews..."):
            resp = requests.get(f"{API_URL}/analysis")
            st.session_state.analysis_result = resp.json()

    result = st.session_state.analysis_result
    if result is not None:
        if result.get("total_interviews", 0) == 0:
            st.warning("No completed interviews found in the database.")
        else:
            st.metric("Total Interviews", result["total_interviews"])

            st.divider()

            ch1, ch2, ch3 = st.columns(3)

            with ch1:
                st.subheader("Sentiment Distribution")
                dist = result["sentiment_distribution"]
                if any(v > 0 for v in dist.values()):
                    fig_dist = go.Figure(
                        go.Bar(
                            x=list(dist.keys()),
                            y=list(dist.values()),
                            marker=dict(
                                color=["#2ecc71", "#95a5a6", "#e74c3c", "#3498db"]
                            ),
                            text=list(dist.values()),
                            textposition="outside",
                            textfont=dict(size=16, family="Arial Black"),
                        )
                    )
                    fig_dist.update_layout(
                        xaxis_title="Sentiment",
                        yaxis_title="Interviews",
                        xaxis=dict(
                            tickfont=dict(size=14, family="Arial Black"),
                            title_font=dict(size=15, family="Arial Black"),
                        ),
                        yaxis=dict(
                            tickfont=dict(size=14, family="Arial Black"),
                            title_font=dict(size=15, family="Arial Black"),
                        ),
                        showlegend=False,
                        margin=dict(t=20, b=20),
                    )
                    st.plotly_chart(fig_dist, use_container_width=True)
                else:
                    st.info("No summaries yet — complete an interview first.")

            with ch2:
                st.subheader("Sentiment Proportions")
                dist = result["sentiment_distribution"]
                if any(v > 0 for v in dist.values()):
                    colors = ["#2ecc71", "#95a5a6", "#e74c3c", "#3498db"]
                    fig_donut = go.Figure(
                        go.Pie(
                            labels=list(dist.keys()),
                            values=list(dist.values()),
                            hole=0.5,
                            marker=dict(colors=colors),
                            textinfo="label+percent",
                            textfont=dict(size=15, family="Arial Black"),
                            hovertemplate=(
                                "<b>%{label}</b><br>"
                                "Count: %{value}<br>"
                                "Share: %{percent}<extra></extra>"
                            ),
                        )
                    )
                    fig_donut.update_layout(
                        showlegend=False,
                        margin=dict(t=20, b=20),
                    )
                    st.plotly_chart(fig_donut, use_container_width=True)
                else:
                    st.info("No summaries yet — complete an interview first.")

            with ch3:
                st.subheader("Top Keywords")
                keywords = result["keywords"][:15]
                if keywords:
                    fig_kw = go.Figure(
                        go.Bar(
                            x=[k["relevance"] for k in keywords],
                            y=[k["keyword"] for k in keywords],
                            orientation="h",
                            marker=dict(
                                color=[k["relevance"] for k in keywords],
                                colorscale="Blues",
                            ),
                            customdata=[k["frequency"] for k in keywords],
                            hovertemplate=(
                                "<b>%{y}</b><br>"
                                "Relevance: %{x:.4f}<br>"
                                "Frequency: %{custom data}<extra></extra>"
                            ),
                            text=[f"{k['frequency']}×" for k in keywords],
                            textposition="outside",
                            textfont=dict(size=14, family="Arial Black"),
                        )
                    )
                    fig_kw.update_layout(
                        yaxis=dict(
                            autorange="reversed",
                            tickfont=dict(size=13, family="Arial Black"),
                        ),
                        xaxis=dict(
                            tickfont=dict(size=13, family="Arial Black"),
                            title=dict(
                                text="Relevance",
                                font=dict(size=15, family="Arial Black"),
                            ),
                        ),
                        showlegend=False,
                        margin=dict(t=20, b=20, r=60),
                    )
                    st.plotly_chart(fig_kw, use_container_width=True)

    st.divider()
    st.subheader("Session Reports")

    all_reports = get_reports()

    if not all_reports:
        st.info("No completed interviews yet.")
    else:

        def _report_label(r: dict) -> str:
            raw = r.get("completed_at", "")
            try:
                dt = datetime.fromisoformat(raw).astimezone(
                    ZoneInfo("Europe/Bucharest")
                )
                date_str = dt.strftime("%Y-%m-%d %H:%M EEST")
            except (ValueError, KeyError):
                date_str = raw[:16] if raw else "unknown date"
            return (
                f"{r.get('topic', 'Unknown')} — {r['session_id'][:8]}... — {date_str}"
            )

        report_map = {
            _report_label(r): r
            for r in sorted(
                all_reports,
                key=lambda r: r.get("completed_at", ""),
                reverse=True,
            )
        }

        selected_label = st.selectbox("Select a session", list(report_map.keys()))
        rep = report_map[selected_label]

        summary = rep.get("summary") or ""
        key_points = rep.get("key_points") or []
        themes = rep.get("themes") or []
        sentiment = rep.get("sentiment") or ""

        if not summary and not key_points and not themes:
            st.info("No answers were recorded for this session.")
        else:
            c1, c2 = st.columns([2, 1])
            with c1:
                st.markdown("**Summary**")
                st.write(summary or "—")
                st.markdown("**Key Points**")
                for kp in key_points:
                    st.markdown(f"- {kp}")
            with c2:
                st.markdown("**Themes**")
                for t in themes:
                    st.markdown(f"- {t}")
                st.markdown("**Sentiment**")
                st.write(sentiment.capitalize() if sentiment else "—")
