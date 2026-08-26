"""Modern Streamlit UI for the Chat-with-Website RAG application.

Frontend responsibilities:
- Website URL input
- Backend health status
- Chat rendering
- Suggested prompts
- Retrieved source display
- Session controls

All ingestion, embedding, retrieval, session, and LLM logic
remains inside the FastAPI backend.
"""

from __future__ import annotations

import html
from textwrap import dedent
from urllib.parse import urlparse

import streamlit as st

from api_client import (
    APIClientError,
    check_backend_health,
    ingest_website,
    send_chat_message,
)


# ============================================================================
# PAGE CONFIG
# ============================================================================

st.set_page_config(
    page_title="SiteSense AI",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================================
# HTML / CSS HELPERS
# ============================================================================


def ui(markup: str) -> None:
    """Render HTML directly without Markdown parsing."""
    st.html(dedent(markup))


def safe(value: object) -> str:
    """Escape external text before using it inside custom HTML."""
    return html.escape(str(value or ""))


def get_domain(url: str | None) -> str:
    if not url:
        return ""

    try:
        parsed = urlparse(url)

        if parsed.netloc:
            return parsed.netloc

        return url

    except Exception:
        return url


# ============================================================================
# GLOBAL CSS
# ============================================================================


def inject_css() -> None:
    ui(
        """
        <style>

        :root {
            --bg: #080d16;
            --sidebar: #0a101b;
            --surface: #0f1724;
            --surface-soft: #111b2b;

            --text: #f8fafc;
            --text-soft: #cbd5e1;
            --muted: #94a3b8;
            --subtle: #64748b;

            --border: rgba(148, 163, 184, 0.12);
            --border-hover: rgba(125, 211, 252, 0.30);

            --blue: #38bdf8;
            --indigo: #818cf8;
            --green: #34d399;
            --red: #fb7185;
        }


        /* --------------------------------------------------------------
           GLOBAL PAGE
        -------------------------------------------------------------- */

        .stApp {
            background:
                radial-gradient(
                    circle at 80% 0%,
                    rgba(56, 189, 248, 0.07),
                    transparent 28%
                ),
                radial-gradient(
                    circle at 20% 8%,
                    rgba(129, 140, 248, 0.06),
                    transparent 25%
                ),
                var(--bg);
        }


        .block-container {
            max-width: 1160px;
            padding-top: 2rem;
            padding-bottom: 5rem;
        }


        #MainMenu,
        footer,
        [data-testid="stToolbar"] {
            visibility: hidden;
        }


        header[data-testid="stHeader"] {
            background: transparent;
        }


        /* --------------------------------------------------------------
           SIDEBAR
        -------------------------------------------------------------- */

        section[data-testid="stSidebar"] {
            background: var(--sidebar);
            border-right: 1px solid var(--border);
        }


        section[data-testid="stSidebar"] > div {
            padding-top: 1.2rem;
        }


        .sidebar-brand {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            margin-bottom: 1.9rem;
        }


        .sidebar-brand-icon {
            width: 40px;
            height: 40px;

            display: flex;
            align-items: center;
            justify-content: center;

            border-radius: 12px;

            background:
                linear-gradient(
                    135deg,
                    rgba(56, 189, 248, 0.16),
                    rgba(99, 102, 241, 0.18)
                );

            border: 1px solid rgba(125, 211, 252, 0.15);

            font-size: 1.05rem;
        }


        .sidebar-brand-title {
            color: var(--text);
            font-size: 1rem;
            font-weight: 760;
        }


        .sidebar-brand-subtitle {
            color: var(--subtle);
            font-size: 0.69rem;
            margin-top: 2px;
        }


        .sidebar-label {
            color: var(--subtle);

            font-size: 0.66rem;
            font-weight: 780;

            text-transform: uppercase;
            letter-spacing: 0.11em;

            margin: 1.3rem 0 0.65rem;
        }


        .status-box {
            border: 1px solid var(--border);
            background: rgba(15, 23, 36, 0.55);

            border-radius: 12px;

            padding: 0.75rem 0.85rem;

            color: var(--text-soft);

            font-size: 0.82rem;
        }


        .status-dot-online,
        .status-dot-offline {
            width: 8px;
            height: 8px;

            border-radius: 999px;

            display: inline-block;

            margin-right: 0.45rem;
        }


        .status-dot-online {
            background: var(--green);

            box-shadow:
                0 0 10px rgba(52, 211, 153, 0.85);
        }


        .status-dot-offline {
            background: var(--red);
        }


        .active-source-card {
            border: 1px solid rgba(52, 211, 153, 0.14);

            background: rgba(16, 185, 129, 0.045);

            border-radius: 12px;

            padding: 0.8rem 0.85rem;

            margin-bottom: 0.8rem;
        }


        .active-source-label {
            color: var(--subtle);

            font-size: 0.64rem;
            font-weight: 760;

            letter-spacing: 0.08em;
            text-transform: uppercase;

            margin-bottom: 0.28rem;
        }


        .active-source-domain {
            color: #d1fae5;

            font-size: 0.84rem;
            font-weight: 650;

            overflow-wrap: anywhere;
        }


        /* --------------------------------------------------------------
           HEADER
        -------------------------------------------------------------- */

        .app-header {
            display: flex;

            align-items: center;
            justify-content: space-between;

            gap: 1rem;

            margin-bottom: 2.2rem;
        }


        .app-brand {
            display: flex;
            align-items: center;
            gap: 0.9rem;
        }


        .app-logo {
            width: 52px;
            height: 52px;

            display: flex;
            justify-content: center;
            align-items: center;

            border-radius: 16px;

            font-size: 1.4rem;

            background:
                linear-gradient(
                    135deg,
                    rgba(56, 189, 248, 0.18),
                    rgba(99, 102, 241, 0.21)
                );

            border: 1px solid rgba(125, 211, 252, 0.16);

            box-shadow:
                0 16px 40px rgba(0, 0, 0, 0.20);
        }


        .app-heading-row {
            display: flex;

            align-items: center;

            gap: 0.55rem;

            flex-wrap: wrap;
        }


        .app-heading {
            color: var(--text);

            font-size: 1.9rem;
            font-weight: 800;

            letter-spacing: -0.04em;
        }


        .rag-chip {
            padding: 0.30rem 0.56rem;

            border-radius: 999px;

            color: #c7d2fe;

            font-size: 0.66rem;
            font-weight: 780;

            letter-spacing: 0.04em;

            background: rgba(99, 102, 241, 0.09);

            border:
                1px solid rgba(129, 140, 248, 0.22);
        }


        .app-tagline {
            color: var(--muted);

            font-size: 0.9rem;

            margin-top: 0.25rem;
        }


        .api-status {
            display: inline-flex;

            align-items: center;

            gap: 0.35rem;

            color: #a7f3d0;

            background: rgba(16, 185, 129, 0.07);

            border: 1px solid rgba(52, 211, 153, 0.17);

            border-radius: 999px;

            padding: 0.42rem 0.68rem;

            font-size: 0.73rem;
            font-weight: 700;
        }


        .api-status.offline {
            color: #fecdd3;

            background: rgba(244, 63, 94, 0.07);

            border-color: rgba(251, 113, 133, 0.17);
        }


        /* --------------------------------------------------------------
           HERO
        -------------------------------------------------------------- */

        .hero-card {
            position: relative;

            overflow: hidden;

            border: 1px solid var(--border);

            border-radius: 24px;

            min-height: 365px;

            display: flex;
            align-items: center;
            justify-content: center;

            text-align: center;

            background:
                linear-gradient(
                    180deg,
                    rgba(15, 23, 36, 0.82),
                    rgba(9, 14, 24, 0.92)
                );

            box-shadow:
                0 28px 70px rgba(0, 0, 0, 0.22);

            margin-bottom: 1.4rem;
        }


        .hero-card::before {
            content: "";

            position: absolute;

            width: 300px;
            height: 300px;

            right: -100px;
            top: -170px;

            background:
                radial-gradient(
                    circle,
                    rgba(56, 189, 248, 0.14),
                    transparent 65%
                );
        }


        .hero-card::after {
            content: "";

            position: absolute;

            width: 250px;
            height: 250px;

            left: -80px;
            bottom: -140px;

            background:
                radial-gradient(
                    circle,
                    rgba(129, 140, 248, 0.12),
                    transparent 65%
                );
        }


        .hero-content {
            z-index: 1;

            max-width: 680px;

            padding: 2.8rem 2rem;
        }


        .hero-logo {
            width: 66px;
            height: 66px;

            display: flex;
            justify-content: center;
            align-items: center;

            margin: 0 auto 1.25rem;

            border-radius: 19px;

            font-size: 1.65rem;

            background:
                linear-gradient(
                    135deg,
                    rgba(14, 165, 233, 0.20),
                    rgba(99, 102, 241, 0.22)
                );

            border: 1px solid rgba(129, 140, 248, 0.19);
        }


        .hero-title {
            color: var(--text);

            font-size: 2.1rem;
            font-weight: 810;

            letter-spacing: -0.045em;

            margin-bottom: 0.85rem;
        }


        .hero-description {
            color: var(--muted);

            line-height: 1.7;

            font-size: 0.98rem;
        }


        .hero-hint {
            color: var(--subtle);

            font-size: 0.78rem;

            margin-top: 1.3rem;
        }


        /* --------------------------------------------------------------
           FEATURES
        -------------------------------------------------------------- */

        .feature-card {
            min-height: 150px;

            border-radius: 15px;

            border: 1px solid var(--border);

            background: rgba(15, 23, 36, 0.48);

            padding: 1.15rem;

            transition:
                transform 0.15s ease,
                border-color 0.15s ease;
        }


        .feature-card:hover {
            transform: translateY(-2px);

            border-color: var(--border-hover);
        }


        .feature-icon {
            font-size: 1.15rem;

            margin-bottom: 0.7rem;
        }


        .feature-title {
            color: var(--text-soft);

            font-size: 0.88rem;
            font-weight: 700;

            margin-bottom: 0.4rem;
        }


        .feature-description {
            color: var(--subtle);

            font-size: 0.77rem;

            line-height: 1.55;
        }


        /* --------------------------------------------------------------
           ACTIVE KNOWLEDGE SOURCE
        -------------------------------------------------------------- */

        .knowledge-banner {
            display: flex;

            gap: 0.75rem;

            align-items: center;

            border-radius: 14px;

            padding: 0.85rem 1rem;

            margin-bottom: 1.45rem;

            border: 1px solid rgba(52, 211, 153, 0.14);

            background:
                linear-gradient(
                    90deg,
                    rgba(16, 185, 129, 0.055),
                    rgba(15, 23, 36, 0.25)
                );
        }


        .knowledge-icon {
            width: 38px;
            height: 38px;

            display: flex;
            align-items: center;
            justify-content: center;

            border-radius: 11px;

            color: #6ee7b7;

            background: rgba(52, 211, 153, 0.08);
        }


        .knowledge-label {
            color: var(--subtle);

            font-size: 0.63rem;
            font-weight: 780;

            letter-spacing: 0.09em;

            text-transform: uppercase;
        }


        .knowledge-domain {
            color: var(--text-soft);

            font-size: 0.88rem;
            font-weight: 650;

            margin-top: 0.12rem;
        }


        /* --------------------------------------------------------------
           SUGGESTED PROMPTS
        -------------------------------------------------------------- */

        .suggested-label {
            color: var(--subtle);

            text-align: center;

            text-transform: uppercase;

            letter-spacing: 0.09em;

            font-size: 0.64rem;
            font-weight: 760;

            margin: 0.9rem 0 0.6rem;
        }


        /* --------------------------------------------------------------
           STREAMLIT WIDGETS
        -------------------------------------------------------------- */

        [data-testid="stTextInput"] input {
            background: rgba(15, 23, 36, 0.9) !important;

            color: var(--text-soft) !important;

            border: 1px solid var(--border) !important;

            border-radius: 11px !important;
        }


        [data-testid="stTextInput"] input:focus {
            border-color:
                rgba(56, 189, 248, 0.48) !important;

            box-shadow:
                0 0 0 1px rgba(56, 189, 248, 0.12) !important;
        }


        .stButton > button {
            min-height: 2.65rem;

            border-radius: 11px;

            border: 1px solid var(--border);

            font-weight: 650;

            transition:
                transform 0.14s ease,
                border-color 0.14s ease;
        }


        .stButton > button:hover {
            transform: translateY(-1px);

            border-color: var(--border-hover);
        }


        button[kind="primary"] {
            color: white !important;

            background:
                linear-gradient(
                    135deg,
                    #0284c7,
                    #6366f1
                ) !important;

            border: none !important;
        }


        /* --------------------------------------------------------------
           CHAT
        -------------------------------------------------------------- */

        [data-testid="stChatMessage"] {
            background: rgba(15, 23, 36, 0.42);

            border: 1px solid rgba(148, 163, 184, 0.08);

            border-radius: 16px;

            padding: 0.65rem;

            margin-bottom: 0.75rem;
        }


        [data-testid="stChatInput"] {
            background: rgba(13, 20, 33, 0.95);

            border-radius: 14px;
        }


        /* --------------------------------------------------------------
           SOURCES
        -------------------------------------------------------------- */

        .source-card {
            border-radius: 13px;

            border: 1px solid var(--border);

            background: rgba(15, 23, 36, 0.55);

            padding: 0.9rem 1rem;

            margin: 0.55rem 0;
        }


        .source-card-title {
            color: #7dd3fc;

            font-size: 0.64rem;
            font-weight: 780;

            letter-spacing: 0.09em;

            text-transform: uppercase;

            margin-bottom: 0.45rem;
        }


        .source-card-content {
            color: var(--text-soft);

            font-size: 0.79rem;

            line-height: 1.6;

            overflow-wrap: anywhere;
        }


        /* --------------------------------------------------------------
           FOOTER
        -------------------------------------------------------------- */

        .footer {
            text-align: center;

            color: #475569;

            font-size: 0.7rem;

            padding-top: 2.5rem;
        }


        .footer strong {
            color: #64748b;
        }


        @media (max-width: 800px) {

            .app-header {
                flex-direction: column;

                align-items: flex-start;
            }


            .app-heading {
                font-size: 1.55rem;
            }


            .hero-title {
                font-size: 1.65rem;
            }

        }

        </style>
        """
    )


# ============================================================================
# SESSION STATE
# ============================================================================


def init_session_state() -> None:
    st.session_state.setdefault("session_id", None)
    st.session_state.setdefault("indexed_url", None)
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("pending_prompt", None)


def clear_chat() -> None:
    st.session_state.messages = []
    st.session_state.pending_prompt = None


def reset_website() -> None:
    st.session_state.session_id = None
    st.session_state.indexed_url = None
    st.session_state.messages = []
    st.session_state.pending_prompt = None


# ============================================================================
# HEADER
# ============================================================================


def render_header(backend_online: bool) -> None:
    status_class = "" if backend_online else "offline"
    dot_class = (
        "status-dot-online"
        if backend_online
        else "status-dot-offline"
    )
    status_text = (
        "API Online"
        if backend_online
        else "API Offline"
    )

    ui(
        f"""
        <div class="app-header">
            <div class="app-brand">
                <div class="app-logo">🌐</div>

                <div>
                    <div class="app-heading-row">
                        <div class="app-heading">
                            SiteSense AI
                        </div>

                        <div class="rag-chip">
                            RAG ASSISTANT
                        </div>
                    </div>

                    <div class="app-tagline">
                        Ask questions. Retrieve evidence.
                        Understand websites faster.
                    </div>
                </div>
            </div>

            <div class="api-status {status_class}">
                <span class="{dot_class}"></span>
                <span>{status_text}</span>
            </div>
        </div>
        """
    )


# ============================================================================
# SIDEBAR
# ============================================================================


def render_sidebar(backend_online: bool) -> None:
    with st.sidebar:
        ui(
            """
            <div class="sidebar-brand">
                <div class="sidebar-brand-icon">
                    ✦
                </div>

                <div>
                    <div class="sidebar-brand-title">
                        SiteSense AI
                    </div>

                    <div class="sidebar-brand-subtitle">
                        Website Intelligence
                    </div>
                </div>
            </div>
            """
        )

        ui(
            """
            <div class="sidebar-label">
                System
            </div>
            """
        )

        if backend_online:
            ui(
                """
                <div class="status-box">
                    <span class="status-dot-online"></span>
                    Backend connected
                </div>
                """
            )
        else:
            ui(
                """
                <div class="status-box">
                    <span class="status-dot-offline"></span>
                    Backend unavailable
                </div>
                """
            )

        ui(
            """
            <div class="sidebar-label">
                Website Source
            </div>
            """
        )

        website_url = st.text_input(
            "Website URL",
            placeholder="https://example.com",
            label_visibility="collapsed",
        )

        index_clicked = st.button(
            "✦  Index Website",
            type="primary",
            use_container_width=True,
            disabled=not backend_online,
        )

        if index_clicked:
            website_url = website_url.strip()

            if not website_url:
                st.warning("Please enter a website URL.")

            else:
                with st.spinner(
                    "Fetching and indexing website content..."
                ):
                    try:
                        session_id = ingest_website(
                            website_url
                        )

                        st.session_state.session_id = (
                            session_id
                        )

                        st.session_state.indexed_url = (
                            website_url
                        )

                        st.session_state.messages = []

                        st.session_state.pending_prompt = (
                            None
                        )

                        st.success(
                            "Website indexed successfully."
                        )

                        st.rerun()

                    except APIClientError as exc:
                        st.error(str(exc))

        if not backend_online:
            st.caption(
                "The indexing action is disabled "
                "until the backend becomes available."
            )

        if st.session_state.session_id:
            ui(
                """
                <div class="sidebar-label">
                    Active Knowledge Source
                </div>
                """
            )

            domain = safe(
                get_domain(
                    st.session_state.indexed_url
                )
            )

            ui(
                f"""
                <div class="active-source-card">
                    <div class="active-source-label">
                        Indexed website
                    </div>

                    <div class="active-source-domain">
                        🌐 {domain}
                    </div>
                </div>
                """
            )

            message_count = len(
                st.session_state.messages
            )

            st.caption(
                f"{message_count} message"
                f"{'s' if message_count != 1 else ''}"
                " in this conversation"
            )

            if st.button(
                "Clear Conversation",
                use_container_width=True,
            ):
                clear_chat()
                st.rerun()

            if st.button(
                "Index Another Website",
                use_container_width=True,
            ):
                reset_website()
                st.rerun()

        st.divider()

        st.caption(
            "Answers are generated using "
            "retrieved website content through "
            "a Retrieval-Augmented Generation pipeline."
        )


# ============================================================================
# WELCOME
# ============================================================================


def render_welcome() -> None:
    ui(
        """
        <div class="hero-card">
            <div class="hero-content">

                <div class="hero-logo">
                    ✦
                </div>

                <div class="hero-title">
                    Turn any website into a conversation
                </div>

                <div class="hero-description">
                    Index a public website and explore its
                    content using natural-language questions.
                    Relevant passages are retrieved first and
                    supplied to the language model so answers
                    stay grounded in the website.
                </div>

                <div class="hero-hint">
                    ← Add a website URL from the sidebar to begin
                </div>

            </div>
        </div>
        """
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        ui(
            """
            <div class="feature-card">
                <div class="feature-icon">
                    ◫
                </div>

                <div class="feature-title">
                    Index
                </div>

                <div class="feature-description">
                    Load website content, split it into
                    chunks and generate embeddings.
                </div>
            </div>
            """
        )

    with col2:
        ui(
            """
            <div class="feature-card">
                <div class="feature-icon">
                    ◎
                </div>

                <div class="feature-title">
                    Retrieve
                </div>

                <div class="feature-description">
                    Search the vector store for the most
                    relevant passages for each question.
                </div>
            </div>
            """
        )

    with col3:
        ui(
            """
            <div class="feature-card">
                <div class="feature-icon">
                    ✦
                </div>

                <div class="feature-title">
                    Answer
                </div>

                <div class="feature-description">
                    Generate responses using retrieved
                    website content as grounded context.
                </div>
            </div>
            """
        )


# ============================================================================
# ACTIVE SOURCE BANNER
# ============================================================================


def render_knowledge_banner() -> None:
    domain = safe(
        get_domain(
            st.session_state.indexed_url
        )
    )

    ui(
        f"""
        <div class="knowledge-banner">
            <div class="knowledge-icon">
                ✓
            </div>

            <div>
                <div class="knowledge-label">
                    Knowledge source ready
                </div>

                <div class="knowledge-domain">
                    {domain}
                </div>
            </div>
        </div>
        """
    )


# ============================================================================
# PROMPT SUGGESTIONS
# ============================================================================


SUGGESTED_PROMPTS = [
    (
        "Summarize",
        "Summarize the main content of this website.",
    ),
    (
        "Key Topics",
        "What are the most important topics discussed on this website?",
    ),
    (
        "Products & Services",
        "What products or services does this website offer?",
    ),
]


def render_prompt_suggestions() -> None:
    if st.session_state.messages:
        return

    ui(
        """
        <div class="suggested-label">
            Suggested questions
        </div>
        """
    )

    columns = st.columns(3)

    for index, (
        column,
        prompt_data,
    ) in enumerate(
        zip(
            columns,
            SUGGESTED_PROMPTS,
        )
    ):
        label, prompt = prompt_data

        with column:
            clicked = st.button(
                f"✦  {label}",
                key=f"suggested_prompt_{index}",
                use_container_width=True,
            )

            if clicked:
                st.session_state.pending_prompt = (
                    prompt
                )

                st.rerun()


# ============================================================================
# SOURCES
# ============================================================================


def render_sources(sources) -> None:
    if not sources:
        return

    with st.expander(
        f"Retrieved evidence · {len(sources)} source"
        f"{'s' if len(sources) != 1 else ''}",
        expanded=False,
    ):
        st.caption(
            "These retrieved passages were supplied "
            "to the LLM as context for the answer."
        )

        for index, source in enumerate(
            sources,
            start=1,
        ):
            source_content = safe(
                getattr(
                    source,
                    "content",
                    "",
                )
            )

            ui(
                f"""
                <div class="source-card">
                    <div class="source-card-title">
                        Retrieved Source {index}
                    </div>

                    <div class="source-card-content">
                        {source_content}
                    </div>
                </div>
                """
            )


# ============================================================================
# CHAT MESSAGE PROCESSING
# ============================================================================


def process_message(question: str) -> None:
    question = question.strip()

    if not question:
        return

    st.session_state.messages.append(
        {
            "role": "user",
            "content": question,
        }
    )

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner(
            "Retrieving relevant content..."
        ):
            try:
                reply = send_chat_message(
                    st.session_state.session_id,
                    question,
                )

                st.markdown(
                    reply.answer
                )

                render_sources(
                    reply.sources
                )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": reply.answer,
                    }
                )

            except APIClientError as exc:
                error_text = (
                    f"⚠️ {exc}"
                )

                st.error(
                    error_text
                )

                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": error_text,
                    }
                )


# ============================================================================
# CHAT PAGE
# ============================================================================


def render_chat() -> None:
    if not st.session_state.session_id:
        render_welcome()
        return

    render_knowledge_banner()

    render_prompt_suggestions()

    for message in st.session_state.messages:
        with st.chat_message(
            message["role"]
        ):
            st.markdown(
                message["content"]
            )

    pending_prompt = (
        st.session_state.pending_prompt
    )

    if pending_prompt:
        st.session_state.pending_prompt = None

        process_message(
            pending_prompt
        )

        return

    question = st.chat_input(
        "Ask anything about the indexed website..."
    )

    if question:
        process_message(
            question
        )


# ============================================================================
# FOOTER
# ============================================================================


def render_footer() -> None:
    ui(
        """
        <div class="footer">
            Built with
            <strong>FastAPI</strong>
            ·
            <strong>LangChain</strong>
            ·
            <strong>FastEmbed</strong>
            ·
            <strong>ChromaDB</strong>
            ·
            <strong>Groq</strong>
            ·
            <strong>Streamlit</strong>
        </div>
        """
    )


# ============================================================================
# MAIN
# ============================================================================


def main() -> None:
    inject_css()

    init_session_state()

    backend_online = (
        check_backend_health()
    )

    render_sidebar(
        backend_online
    )

    render_header(
        backend_online
    )

    render_chat()

    render_footer()


if __name__ == "__main__":
    main()