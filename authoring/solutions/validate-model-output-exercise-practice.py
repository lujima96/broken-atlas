def response_state(status, refused):
    return "refused" if refused else "ready" if status == "completed" else "incomplete"
