"""Streamlit UI for the Chat-with-Website app.

Deliberately thin: this file owns presentation only. All ingestion/RAG logic
lives in the FastAPI backend (see ../backend), which is the piece that would
also serve a different frontend (mobile, another web app, etc.) unchanged.
"""

import streamlit as st

from api_client import APIClientError, check_backend_health, ingest_website, send_chat_message

st.set_page_config(page_title="Chat with Websites", page_icon="🌐", layout="centered")


def _init_session_state() -> None:
    st.session_state.setdefault("session_id", None)
    st.session_state.setdefault("indexed_url", None)
    st.session_state.setdefault("messages", [])  # list[{"role": "user"|"assistant", "content": str}]


def _render_sidebar() -> None:
    with st.sidebar:
        st.header("Settings")

        if not check_backend_health():
            st.error("Backend API is unreachable. Is it running?")

        url = st.text_input("Website URL", placeholder="https://example.com")

        if st.button("Index website", type="primary", use_container_width=True):
            if not url:
                st.warning("Please enter a URL first.")
            else:
                with st.spinner("Fetching and indexing the website..."):
                    try:
                        session_id = ingest_website(url)
                        st.session_state.session_id = session_id
                        st.session_state.indexed_url = url
                        st.session_state.messages = []
                        st.success("Website indexed. Start chatting below!")
                    except APIClientError as exc:
                        st.error(str(exc))

        if st.session_state.session_id:
            st.divider()
            st.caption("Currently chatting with:")
            st.code(st.session_state.indexed_url, language=None)
            if st.button("Reset conversation", use_container_width=True):
                st.session_state.session_id = None
                st.session_state.indexed_url = None
                st.session_state.messages = []
                st.rerun()


def _render_chat() -> None:
    st.title("🌐 Chat with Websites")

    if not st.session_state.session_id:
        st.info("Enter a website URL in the sidebar and click **Index website** to get started.")
        return

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask something about this website...")
    if not user_input:
        return

    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                reply = send_chat_message(st.session_state.session_id, user_input)
                st.markdown(reply.answer)
                if reply.sources:
                    with st.expander(f"Sources ({len(reply.sources)})"):
                        for i, src in enumerate(reply.sources, start=1):
                            st.markdown(f"**{i}.** {src.content}")
                st.session_state.messages.append({"role": "assistant", "content": reply.answer})
            except APIClientError as exc:
                error_text = f"⚠️ {exc}"
                st.error(error_text)
                st.session_state.messages.append({"role": "assistant", "content": error_text})


def main() -> None:
    _init_session_state()
    _render_sidebar()
    _render_chat()


if __name__ == "__main__":
    main()
