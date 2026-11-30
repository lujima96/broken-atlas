def replay_calls(calls, passages, limit):
    return [{"call_id":c["id"],"text":passages.get(c["passage"])} for c in calls[:limit]]
