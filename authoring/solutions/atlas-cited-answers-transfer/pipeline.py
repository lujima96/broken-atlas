import hashlib
import json
import re
from grounding import validate_answer, metrics
from settings import MIN_SOURCES


def retrieve(question, corpus, limit=3):
    terms=set(re.findall(r"[a-z0-9]+",question.lower()))
    scores={id:len(terms & set(re.findall(r"[a-z0-9]+",item["text"].lower()))) for id,item in corpus.items()}
    ids=sorted(scores,key=lambda id:(-scores[id],id))[:limit]
    return {id:corpus[id]["text"] for id in ids if scores[id]>0}


def evaluate(corpus, fixtures, generate):
    rows=[]
    for fixture in fixtures:
        context=retrieve(fixture["question"],corpus)
        invalid=False
        try:
            answer=validate_answer(generate(fixture["id"],fixture["question"],context),context,MIN_SOURCES)
        except (ValueError,RuntimeError):
            invalid=True
            answer={"status":"abstained","answer":"","citations":[]}
        cited=[c["id"] for c in answer["citations"]]
        answered=answer["status"]=="answered"
        supported=answered and answer["answer"]==fixture["expected_answer"] and set(fixture["supporting"]).issubset(cited)
        rows.append({"id":fixture["id"],"answerable":bool(fixture["supporting"]),"answered":answered,
                     "supported":supported,"invalid":invalid,"cited":cited,"supporting":fixture["supporting"],
                     "answer":answer,"retrieved":list(context)})
    digest=hashlib.sha256(json.dumps(corpus,sort_keys=True).encode()).hexdigest()
    return {"mode":"replay","corpus_sha256":digest,"metrics":metrics(rows),"rows":rows}
