from collections import defaultdict

sessions = defaultdict(list)


def get_history(session_id: str):
    return sessions.get(session_id, []).copy()


def save_message(session_id: str, role: str, content: str):
    sessions[session_id].append({
        "role": role,
        "content": content
    })


def clear_history(session_id: str):
    sessions.pop(session_id, None)


def format_history(session_id: str):
    history = get_history(session_id)

    return "\n".join(
        f"{message['role']}: {message['content']}"
        for message in history[-6:]
    )