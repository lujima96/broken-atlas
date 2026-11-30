def answer_metrics(rows):
    yes=[r for r in rows if r["answerable"]]
    no=[r for r in rows if not r["answerable"]]
    return {"coverage":format(sum(r["answered"] and r["supported"] for r in yes)/len(yes),".4f") if yes else None,"false_accept_rate":format(sum(r["answered"] for r in no)/len(no),".4f") if no else None}
