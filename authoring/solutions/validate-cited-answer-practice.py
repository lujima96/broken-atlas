def evidence_valid(citations, passages):
    if not citations:
        return False
    for c in citations:
        if not isinstance(c,dict) or set(c)!={"id","quote"}:
            return False
        if not isinstance(c["id"],str) or c["id"] not in passages or not isinstance(c["quote"],str) or not c["quote"] or c["quote"] not in passages[c["id"]]:
            return False
    return True
