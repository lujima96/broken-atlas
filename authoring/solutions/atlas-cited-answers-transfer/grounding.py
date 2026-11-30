def validate_answer(response, context, minimum_sources):
    if not isinstance(response,dict) or set(response)!={"status","answer","citations"}:
        raise ValueError("invalid answer fields")
    status, answer, citations = response["status"], response["answer"], response["citations"]
    if status=="abstained":
        if answer!="" or citations!=[]:
            raise ValueError("abstention must be empty")
        return response
    if status!="answered" or not isinstance(answer,str) or not answer.strip() or not isinstance(citations,list):
        raise ValueError("invalid answered result")
    ids=set()
    for citation in citations:
        if not isinstance(citation,dict) or set(citation)!={"id","quote"}:
            raise ValueError("invalid citation fields")
        id, quote = citation["id"], citation["quote"]
        if not isinstance(id,str) or id not in context or not isinstance(quote,str) or not quote.strip() or quote not in context[id]:
            raise ValueError("citation lacks a verbatim context quote")
        ids.add(id)
    if len(ids)<minimum_sources:
        raise ValueError("insufficient distinct evidence sources")
    return response


def metrics(rows):
    answerable=[row for row in rows if row["answerable"]]
    unsupported=[row for row in rows if not row["answerable"]]
    correct=sum(len(set(row["cited"]) & set(row["supporting"])) for row in rows)
    total=sum(len(set(row["cited"])) for row in rows)
    return {"questions":len(rows),"answerable":len(answerable),"unsupported":len(unsupported),
        "supported_coverage":sum(row["answered"] and row["supported"] for row in answerable)/len(answerable) if answerable else None,
        "false_accept_rate":sum(row["answered"] for row in unsupported)/len(unsupported) if unsupported else None,
        "citation_precision":correct/total if total else None,
        "invalid":sum(row["invalid"] for row in rows)}
