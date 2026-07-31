
"""
City Assistant - Streamlit UI
A chat interface around a LangChain agent (weather + news tools) with
human-in-the-loop approval for every tool call.
"""
 
import os
import time
import queue
import threading
 
import requests
import streamlit as st
from dotenv import load_dotenv
 
from langchain_mistralai import ChatMistralAI
from langchain.tools import tool
from langchain_core.messages import ToolMessage
from langchain.agents import create_agent
from langchain.agents.middleware import wrap_tool_call
from tavily import TavilyClient
 
load_dotenv()
 
# =========================================================
# Page config
# =========================================================
st.set_page_config(
    page_title="City Assistant",
    page_icon="🏙️",
    layout="centered",
)
 
REQUIRED_KEYS = ["MISTRAL_API_KEY", "OPENWEATHER_API_KEY", "TAVILY_API_KEY"]
 
 
# =========================================================
# Tools
# =========================================================
@tool
def get_weather(city: str) -> str:
    """Get current weather of a city."""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    url = (
        f"http://api.openweathermap.org/data/2.5/weather"
        f"?q={city},IN&appid={api_key}&units=metric"
    )
    response = requests.get(url, timeout=10)
    data = response.json()
 
    if str(data.get("cod")) != "200":
        return f"Error: {data.get('message', 'Could not fetch weather')}"
 
    temp = data["main"]["temp"]
    desc = data["weather"][0]["description"]
    return f"Weather in {city}: {desc}, {temp}°C"
 
 
@tool
def get_news(city: str) -> str:
    """Get latest news about a city."""
    tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
    response = tavily_client.search(
        query=f"latest news in {city}",
        search_depth="basic",
        max_results=3,
    )
    results = response.get("results", [])
 
    if not results:
        return f"No news found for {city}"
 
    news_list = []
    for r in results:
        title = r.get("title", "No title")
        url = r.get("url", "")
        snippet = r.get("content", "")
        news_list.append(f"- {title}\n  🔗 {url}\n  📝 {snippet[:100]}...")
 
    return f"Latest news in {city}:\n\n" + "\n\n".join(news_list)
 
 
TOOLS = [get_weather, get_news]
 
 
# =========================================================
# Session state
# =========================================================
def init_state():
    defaults = {
        "messages": [],          # chat history shown in the UI
        "approval_queue": queue.Queue(),
        "decision_queue": queue.Queue(),
        "agent_thread": None,
        "pending_request": None,
        "result_holder": {},
        "auto_approve": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value
 
 
init_state()
 
 
# =========================================================
# Middleware: routes approval requests through the UI instead of input()
# =========================================================
def make_middleware(approval_q, decision_q, auto_approve_flag):
    @wrap_tool_call
    def human_approval(request, handler):
        if auto_approve_flag["value"]:
            return handler(request)
 
        approval_q.put(
            {
                "tool": request.tool_call["name"],
                "args": request.tool_call.get("args", {}),
                "id": request.tool_call["id"],
            }
        )
        decision = decision_q.get()  # blocks until the UI thread responds
 
        if decision != "yes":
            return ToolMessage(
                content="Tool call denied by user.",
                tool_call_id=request.tool_call["id"],
            )
        return handler(request)
 
    return human_approval
 
 
def run_agent_in_thread(user_input, approval_q, decision_q, auto_approve_flag, result_holder):
    try:
        llm = ChatMistralAI(model="mistral-small-2506")
        middleware = make_middleware(approval_q, decision_q, auto_approve_flag)
        agent = create_agent(
            llm,
            tools=TOOLS,
            system_prompt="You are a helpful city assistant.",
            middleware=[middleware],
        )
        result = agent.invoke({"messages": [{"role": "user", "content": user_input}]})
        result_holder["response"] = result["messages"][-1].content
    except Exception as exc:  # noqa: BLE001
        result_holder["error"] = str(exc)
    finally:
        result_holder["done"] = True
        approval_q.put(None)  # sentinel so the UI stops waiting
 
 
# =========================================================
# Sidebar
# =========================================================
with st.sidebar:
    st.header("⚙️ Settings")
    st.session_state.auto_approve = st.toggle(
        "Auto-approve tool calls",
        value=st.session_state.auto_approve,
        help="When off, you'll be asked to approve every weather/news tool call before it runs.",
    )
 
    st.divider()
    st.subheader("API keys")
    for key in REQUIRED_KEYS:
        ok = bool(os.getenv(key))
        st.write(f"{'✅' if ok else '❌'} `{key}`")
    if not all(os.getenv(k) for k in REQUIRED_KEYS):
        st.caption("Missing keys — add them to your .env file.")
 
    st.divider()
    if st.button("🗑️ Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.pending_request = None
        st.rerun()
 
 
# =========================================================
# Main chat UI
# =========================================================
st.title("🏙️ City Assistant")
st.caption("Ask about the weather or the latest news for any city in India.")
 
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
 
# --- 1. Show any pending tool-approval request ---
if st.session_state.pending_request:
    req = st.session_state.pending_request
    with st.chat_message("assistant"):
        st.warning(f"🔧 The agent wants to call **`{req['tool']}`** with `{req['args']}`")
        col1, col2 = st.columns(2)
        approve = col1.button("✅ Approve", key=f"approve_{req['id']}", use_container_width=True)
        deny = col2.button("❌ Deny", key=f"deny_{req['id']}", use_container_width=True)
 
    if approve or deny:
        st.session_state.decision_queue.put("yes" if approve else "no")
        st.session_state.pending_request = None
        st.rerun()
    st.stop()
 
# --- 2. If an agent run is in progress, poll it for events ---
if st.session_state.agent_thread is not None:
    approval_q = st.session_state.approval_queue
    result_holder = st.session_state.result_holder
 
    with st.spinner("Agent is working..."):
        while True:
            if not approval_q.empty():
                item = approval_q.get()
                if item is None:
                    break  # agent finished, no more approvals needed
                st.session_state.pending_request = item
                st.rerun()
            if result_holder.get("done"):
                break
            time.sleep(0.2)
 
    st.session_state.agent_thread.join()
 
    if "error" in result_holder:
        final_text = f"⚠️ Something went wrong: {result_holder['error']}"
    else:
        final_text = result_holder.get("response", "(no response)")
 
    st.session_state.messages.append({"role": "assistant", "content": final_text})
    st.session_state.agent_thread = None
    st.session_state.result_holder = {}
    st.rerun()
 
# --- 3. Chat input ---
user_input = st.chat_input("Ask about weather or news for a city...")
if user_input:
    if not all(os.getenv(k) for k in REQUIRED_KEYS):
        st.error("One or more required API keys are missing. Check the sidebar.")
    else:
        st.session_state.messages.append({"role": "user", "content": user_input})
 
        st.session_state.approval_queue = queue.Queue()
        st.session_state.decision_queue = queue.Queue()
        st.session_state.result_holder = {}
 
        auto_flag = {"value": st.session_state.auto_approve}
        thread = threading.Thread(
            target=run_agent_in_thread,
            args=(
                user_input,
                st.session_state.approval_queue,
                st.session_state.decision_queue,
                auto_flag,
                st.session_state.result_holder,
            ),
            daemon=True,
        )
        st.session_state.agent_thread = thread
        thread.start()
        st.rerun()