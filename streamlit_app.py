import uuid

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="ShopEase Support", page_icon="💬")
st.title("ShopEase Customer Support")


def new_session() -> None:
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []


if "session_id" not in st.session_state:
    new_session()

# Handle new input first, so the sidebar and chat below show up-to-date data
prompt = st.chat_input("How can we help you today?")
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.spinner("Thinking..."):
        try:
            r = requests.post(
                f"{API_URL}/chat",
                json={"message": prompt, "session_id": st.session_state.session_id},
                timeout=60,
            )
            r.raise_for_status()
            data = r.json()
            st.session_state.messages.append(
                {"role": "assistant", "content": data["response"], "meta": data}
            )
        except requests.RequestException as e:
            st.session_state.messages.append(
                {"role": "assistant", "content": f"Sorry, something went wrong: {e}"}
            )

with st.sidebar:
    st.header("Session")
    st.caption(f"ID: {st.session_state.session_id[:8]}")
    if st.button("New conversation"):
        new_session()
        st.rerun()

    st.divider()
    st.header("Open tickets (agent view)")
    try:
        tickets = requests.get(
            f"{API_URL}/tickets", params={"status": "open"}, timeout=10
        ).json()
        st.caption(f"{len(tickets)} open")
        for t in tickets[:10]:
            st.write(f"**#{t['id']}** · {t['reason']}")
            st.caption(t["customer_message"])
    except requests.RequestException:
        st.warning("Backend not reachable")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        meta = m.get("meta")
        if meta:
            if meta["escalate"]:
                st.warning(f"Escalated to a human agent (ticket #{meta['ticket_id']})")
            with st.expander("Details"):
                st.write(f"**Intent:** {meta['intent']}")
                if meta.get("reason"):
                    st.write(f"**Reason:** {meta['reason']}")
                if meta["sources"]:
                    st.write("**Sources:** " + ", ".join(meta["sources"]))