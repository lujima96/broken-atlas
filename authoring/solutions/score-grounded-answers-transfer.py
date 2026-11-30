def citation_precision(rows):
    correct=sum(len(set(r["cited"]) & set(r["supported"])) for r in rows)
    total=sum(len(set(r["cited"])) for r in rows)
    return [correct,total,format(correct/total,".4f") if total else None]
