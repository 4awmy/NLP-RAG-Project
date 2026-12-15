"""Minimal Streamlit shell; connect graph invocation and resume controls."""
import streamlit as st

st.set_page_config(page_title="Agentic RAG", page_icon="🔎")
st.title("Agentic RAG")
st.caption("Starter interface for a routed, human-reviewed RAG workflow.")
st.info("Connect a persistent graph checkpointer and render clarification/review interrupts here.")
question = st.chat_input("Ask a question")
if question:
    st.chat_message("user").write(question)
    st.chat_message("assistant").write("The graph UI invocation is an integration point in this scaffold.")
