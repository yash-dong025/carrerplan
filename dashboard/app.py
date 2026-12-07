from __future__ import annotations

import json
import os
import platform
import urllib.error
import urllib.request

import streamlit as st


API_URL = os.getenv("CAREERPILOT_API", "http://127.0.0.1:8000")


def api(path: str, method: str = "GET", payload: dict | None = None):
    body = json.dumps(payload).encode() if payload is not None else None
    token = os.getenv("CAREERPILOT_API_TOKEN", "")
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(API_URL + path, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.loads(response.read())
    except (urllib.error.URLError, urllib.error.HTTPError) as error:
        return {"error": f"API unavailable: {error}"}


st.set_page_config(page_title="CareerPilot", page_icon="🧭", layout="wide")
st.title("CareerPilot")
with st.expander("Gmail connection"):
    gmail = api("/v1/connectors/gmail")
    if "error" in gmail:
        st.warning(gmail["error"])
    else:
        st.write(f"Gmail: {gmail['state']}")
        st.caption(gmail.get("reason", ""))
        st.caption("Live sending disabled during setup.")
dashboard = api("/v1/dashboard")
if "error" in dashboard:
    st.error(dashboard["error"])
    st.stop()

mode = dashboard.get("mode", "demo").upper()
st.caption(f"{mode} mode · {dashboard.get('timezone', 'Asia/Kolkata')} · {'PAUSED' if dashboard.get('paused') else 'RUNNING'}")

session = dashboard.get("session", {})
st.subheader("Mac Work Session")
if platform.system() != "Darwin":
    st.info("Work Session controls are available on the local Mac only.")
else:
    session_state = session.get("state", "idle")
    st.caption(
        f"State: {session_state.title()} · interval {session.get('interval_minutes', 60)} min · "
        f"last run {dashboard.get('last_run_at') or 'never'} · next run {dashboard.get('next_run_at') or 'not scheduled'}"
    )
    interval = st.number_input("Run interval (minutes)", min_value=1, max_value=1440, value=int(session.get("interval_minutes", 60)), step=1)
    session_columns = st.columns(7)
    if session_columns[0].button("Save interval"):
        api("/v1/session", "PUT", {"interval_minutes": int(interval)})
        st.rerun()
    if session_columns[1].button("Start Work"):
        api("/v1/session/start", "POST", {})
        st.rerun()
    if session_columns[2].button("Pause Work"):
        api("/v1/session/pause", "POST", {})
        st.rerun()
    if session_columns[3].button("Run all now"):
        result = api("/v1/session/run", "POST", {})
        st.write(result)
        st.rerun()
    for column, pipeline in zip(session_columns[4:], ("jobs", "freelance", "inbox")):
        if column.button(f"Run {pipeline}"):
            result = api(f"/v1/session/run/{pipeline}", "POST", {})
            st.write(result)
            st.rerun()

if dashboard.get("paused"):
    st.warning("All sending paused. Existing approvals remain pending.")
if st.button("Run dry-run"):
    for pipeline in ("jobs", "freelance", "inbox"):
        result = api(f"/v1/runs/{pipeline}", "POST", {"idempotency_key": f"ui-{pipeline}-manual", "trigger": "manual"})
        st.write(pipeline, result)
    st.rerun()
if st.button("Pause all sending"):
    api("/v1/control/pause", "POST", {})
    st.rerun()

cards = [
    ("Jobs found", dashboard.get("jobs_found", 0)),
    ("Freelance qualified", dashboard.get("freelance_qualified", 0)),
    ("Human replies", dashboard.get("human_replies", 0)),
    ("Interviews", dashboard.get("interviews", 0)),
    ("Needs action", dashboard.get("needs_action", 0)),
    ("Live sends", dashboard.get("live_sends", 0)),
    ("Drafts", dashboard.get("draft_count", dashboard.get("drafts", 0))),
]
columns = st.columns(len(cards))
for column, (label, value) in zip(columns, cards):
    column.metric(label, value)

st.subheader("Draft queue")
drafts = api("/v1/drafts")
if not drafts:
    st.info("No drafts yet. Run dry-run to import fixture leads.")
else:
    for draft in drafts:
        with st.expander(f"{draft['pipeline'].title()} · {draft['title']} · {draft['state']}"):
            st.write(f"Recipient: {draft['recipient']}")
            st.write(f"Subject: {draft['subject']}")
            st.text_area("Body", draft["body"], key=f"body-{draft['id']}", height=140)
            if draft["state"] == "draft" and st.button("Approve exact draft", key=f"approve-{draft['id']}"):
                result = api(f"/v1/drafts/{draft['id']}/approve", "POST", {})
                st.write(result)
                st.rerun()
            if draft["state"] == "approved" and st.button("Enqueue demo send", key=f"enqueue-{draft['id']}"):
                result = api(f"/v1/drafts/{draft['id']}/enqueue", "POST", {"idempotency_key": f"ui-{draft['id']}"})
                st.write(result)
                st.rerun()

st.subheader("Recent activity")
st.dataframe(dashboard.get("recent_activity", []), use_container_width=True, hide_index=True)
