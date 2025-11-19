import os
import threading
import uuid
import json
import tempfile
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from dotenv import load_dotenv

# ensure env is loaded BEFORE importing agent
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"), override=True)

# import your workflow
import sys
sys.path.append(os.path.dirname(__file__))  # in case agent.py is in backend/
from agent import run_full_workflow

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

# In-memory session store
SESSIONS = {}  # session_id -> {"status", "progress", "last_state", "error", "articles": [], "plan": [], "topics": [], "briefs": []}

TOTAL_NODES = 13  # matches your Streamlit list/graph (approx path); adjust if needed

def _extract_progress_payload(state: dict):
    """Pick the useful bits the frontend needs at each step."""
    payload = {
        "keywords": state.get("keywords"),
        "enriched_keywords": state.get("enriched_keywords"),
        "keyword_clusters": state.get("keyword_clusters"),
        "user_preferences": state.get("user_preferences"),
        "scored_and_tagged_topics": state.get("scored_and_tagged_topics"),
        "content_plan": state.get("content_plan"),
        "content_briefs": state.get("content_briefs"),
        "current_brief_index": state.get("current_brief_index"),
        "current_content_brief": state.get("current_content_brief"),
        "target_keyword": state.get("target_keyword"),
        "serp_analysis": state.get("serp_analysis"),
        "entities_and_semantics": state.get("entities_and_semantics"),
        "article_blueprint": state.get("article_blueprint"),
        "written_article": state.get("written_article"),
        "verification_results": state.get("verification_results"),
        "media_plan": state.get("media_plan"),
        "final_article": state.get("final_article"),
        "completed_articles": state.get("completed_articles", []),
    }
    return payload

def _run_agent_thread(session_id: str, initial_query: str, preferences: dict, uploaded_path: str | None):
    try:
        SESSIONS[session_id] = {
            "status": "running",
            "progress": 0.0,
            "last_state": None,
            "error": None,
            "articles": [],
            "plan": [],
            "topics": [],
            "briefs": [],
            "session_id": session_id,
        }

        # If a file was uploaded, pass its path as initial_query
        effective_query = uploaded_path if uploaded_path else initial_query

        step = 0
        last_state = None
        for state in run_full_workflow(effective_query, preferences):
            step += 1
            last_state = state
            progress = min(step / TOTAL_NODES, 0.99)

            payload = _extract_progress_payload(state)
            # capture plan/topics/briefs if present
            if payload.get("content_plan"):
                SESSIONS[session_id]["plan"] = payload["content_plan"]
            if payload.get("scored_and_tagged_topics"):
                SESSIONS[session_id]["topics"] = payload["scored_and_tagged_topics"]
            if payload.get("content_briefs"):
                SESSIONS[session_id]["briefs"] = payload["content_briefs"]
            if payload.get("completed_articles"):
                SESSIONS[session_id]["articles"] = payload["completed_articles"]

            SESSIONS[session_id].update({
                "status": "running",
                "progress": progress,
                "last_state": payload,
            })

        # End state
        if last_state:
            final_payload = _extract_progress_payload(last_state)
            SESSIONS[session_id].update({
                "status": "completed",
                "progress": 1.0,
                "last_state": final_payload,
                "articles": final_payload.get("completed_articles", SESSIONS[session_id]["articles"]),
            })
        else:
            SESSIONS[session_id].update({
                "status": "error",
                "error": "No state produced",
            })
    except Exception as e:
        SESSIONS[session_id].update({
            "status": "error",
            "error": str(e),
        })


@app.post("/api/start-workflow")
def start_workflow():
    """
    JSON body:
    {
      "keywords": "seo tools, keyword research",
      "preferences": {"frequency": "weekly","business_focus": "traffic","time_horizon": 30}
    }

    or multipart/form-data with file under "file" + JSON fields in form for preferences.
    """
    # support multipart (file upload)
    uploaded_path = None
    if request.content_type and request.content_type.startswith("multipart/form-data"):
        keywords = request.form.get("keywords", "")
        prefs_raw = request.form.get("preferences", "{}")
        try:
            preferences = json.loads(prefs_raw or "{}")
        except:
            preferences = {}
        f = request.files.get("file")
        if f:
            # save to temp file (keep extension to let agent detect csv/xlsx)
            suffix = os.path.splitext(f.filename)[1] or ""
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            f.save(tmp.name)
            uploaded_path = tmp.name
    else:
        data = request.get_json(force=True, silent=True) or {}
        keywords = data.get("keywords", "")
        preferences = data.get("preferences", {})

    session_id = str(uuid.uuid4())
    thread = threading.Thread(
        target=_run_agent_thread,
        args=(session_id, keywords, preferences, uploaded_path),
        daemon=True,
    )
    thread.start()

    return jsonify({"session_id": session_id})


@app.get("/api/status/<session_id>")
def get_status(session_id):
    s = SESSIONS.get(session_id)
    if not s:
        return jsonify({"error": "session not found"}), 404
    # small response for polling
    return jsonify({
        "session_id": session_id,
        "status": s["status"],
        "progress": s["progress"],
        "error": s.get("error"),
    })


@app.get("/api/result/<session_id>")
def get_result(session_id):
    s = SESSIONS.get(session_id)
    if not s:
        return jsonify({"error": "session not found"}), 404
    return jsonify({
        "session_id": session_id,
        "status": s["status"],
        "progress": s["progress"],
        "plan": s.get("plan", []),
        "topics": s.get("topics", []),
        "briefs": s.get("briefs", []),
        "articles": s.get("articles", []),
        "last_state": s.get("last_state", None),
        "error": s.get("error"),
    })


@app.get("/api/download/<session_id>/<int:article_index>")
def download_article(session_id, article_index: int):
    s = SESSIONS.get(session_id)
    if not s:
        return jsonify({"error": "session not found"}), 404

    articles = s.get("articles") or []
    if article_index < 0 or article_index >= len(articles):
        return jsonify({"error": "article index out of range"}), 404

    article = articles[article_index]
    brief = article.get("brief") or {}
    slug = (brief.get("suggested_slug") or f"article_{article_index+1}").replace(" ", "-")
    content = article.get("article") or ""

    # write to temp file and send
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".md")
    with open(tmp.name, "w", encoding="utf-8") as f:
        f.write(content)
    return send_file(tmp.name, as_attachment=True, download_name=f"{slug}.md", mimetype="text/markdown")


if __name__ == "__main__":
    # Optional: host/port from env
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    app.run(host=host, port=port, debug=True)
