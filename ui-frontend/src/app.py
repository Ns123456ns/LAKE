"""
Lake AI Concierge - Streamlit Frontend.

Connects to the AWS Bedrock AgentCore Runtime to provide a chat interface.
"""

import json
import re
import uuid
from datetime import datetime
from typing import Any

import boto3
import streamlit as st
from utils.logger import setup_logger
from utils.config import settings

log = setup_logger(__name__)

try:
    agentcore_client = boto3.client('bedrock-agentcore', region_name=settings.aws_default_region)
except Exception as e:
    log.error(f"Failed to initialize AWS client: {e}")
    agentcore_client = None


def configure_page():
    """Configures the Streamlit page layout and custom CSS."""
    st.set_page_config(
        page_title="Lake AI Concierge",
        page_icon="🏠",
        layout="wide",
        initial_sidebar_state="collapsed"
    )
    st.markdown("""
        <style>
        h1, h2, h3 { color: rgb(25, 60, 80); }
        .stChatFloatingInputContainer { padding-bottom: 20px; }
        .stDeployButton {display:none;}
        </style>
    """, unsafe_allow_html=True)


def init_session_state():
    """Initializes the session state variables for chat history and session ID."""
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
        log.info(f"New Session Started: {st.session_state.session_id}")


def escape_dollar_signs(text: str) -> str:
    """Escapes bare $ signs to prevent Streamlit from rendering them as LaTeX math delimiters."""
    return re.sub(r'(?<!\\)\$', r'\\$', text)


def parse_agent_response(response_stream: Any) -> str:
    """
    Safely parses the response from AgentCore, handling both JSON objects and raw strings.
    
    Args:
        response_stream: The StreamingBody from the boto3 response.
        
    Returns:
        str: The clean text response to display.
    """
    try:
        raw_data = response_stream.read().decode('utf-8')
        
        try:
            response_body = json.loads(raw_data)
            
            if isinstance(response_body, dict):
                return response_body.get("result", raw_data)
            
            return str(response_body)
            
        except json.JSONDecodeError:
            return raw_data
            
    except Exception as e:
        log.error(f"Error parsing response stream: {e}")
        return "❌ System Error: Failed to process server response."


def process_user_query(prompt: str):
    """
    Sends the user prompt to the remote AWS Bedrock AgentCore Runtime.
    """
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Lake Concierge is thinking..."):

            if not settings.agentcore_runtime_arn:
                error_msg = "❌ Configuration Error: AGENTCORE_RUNTIME_ARN is missing."
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})
                return

            if not agentcore_client:
                error_msg = "❌ Connection Error: AWS Client not initialized."
                st.error(error_msg)
                return

            try:
                payload = json.dumps({"prompt": prompt}).encode('utf-8')

                response = agentcore_client.invoke_agent_runtime(
                    agentRuntimeArn=settings.agentcore_runtime_arn,
                    payload=payload,
                    runtimeSessionId=st.session_state.session_id,
                    contentType='application/json',
                    accept='application/json'
                )

                final_response = parse_agent_response(response['response'])

            except Exception as e:
                log.error(f"AWS Invocation Error: {e}")
                final_response = f"❌ System Error: {str(e)}"

            st.markdown(escape_dollar_signs(final_response))

    st.session_state.messages.append({"role": "assistant", "content": final_response})


def main():
    """Main entry point for the Streamlit application."""
    configure_page()
    init_session_state()

    # Header
    col1, col2, col3 = st.columns([3, 6, 3])
    with col1:
        st.subheader("🏠 Lake AI")
    with col3:
        st.caption(f"☁️ Connected to Cloud | {datetime.now().strftime('%H:%M')}")

    st.markdown("<h1 style='text-align: center;'>How can I help you find a stay?</h1>", unsafe_allow_html=True)

    # Sidebar Tools
    if st.sidebar.button("🧹 New Search"):
        st.session_state.messages = []
        st.session_state.session_id = str(uuid.uuid4())
        st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.caption(f"Session ID:\n`{st.session_state.session_id}`")

    # Render History
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            content = message["content"]
            if message["role"] == "assistant":
                content = escape_dollar_signs(content)
            st.markdown(content)

    # User Input
    if prompt := st.chat_input("Find me a house in London..."):
        process_user_query(prompt)


if __name__ == '__main__':
    main()