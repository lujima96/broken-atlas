def answer_shape(answer):
    if not isinstance(answer,dict) or set(answer)!={"status","answer","citations"}:
        return "invalid"
    if answer["status"]=="abstained" and answer["answer"]=="" and answer["citations"]==[]:
        return "abstained"
    if answer["status"]=="answered" and isinstance(answer["answer"],str) and answer["answer"].strip() and isinstance(answer["citations"],list) and answer["citations"] and all(isinstance(c,dict) for c in answer["citations"]):
        return "answered"
    return "invalid"
