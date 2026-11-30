import json
from pathlib import Path
from typing import Any
from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from ledger_api import create_app as ledger_app
from authorization import authenticator
from store import Store
from risk import validate_model,predict
from retrieval import retrieve
from grounding import validate_answer
from settings import MIN_SOURCES, THRESHOLD, REVISION


class Question(BaseModel):
    model_config=ConfigDict(extra="forbid")
    question: str = Field(min_length=1,max_length=2000)


def create_app(dsn,tokens,model,generate):
    validate_model(model)
    corpus=json.loads(Path("data/manual.json").read_text())
    app=ledger_app(dsn,tokens)
    identity=authenticator(tokens)
    store=Store(dsn)

    @app.get("/version")
    async def version():
        return {"revision":REVISION,"model":model["version"],"corpus":"manual-v1","prompt":"cited-v1"}

    @app.get("/risk/{id}")
    async def risk(id:int,owner:str=Depends(identity)):
        row=await store.get(id)
        if row is None:
            raise HTTPException(404,"reading not found")
        if row["owner"]!=owner:
            raise HTTPException(403,"reading belongs to another operator")
        score=predict(model,row["charge"])
        return {"id":id,"risk":score,"alert":score>=THRESHOLD,"model":model["version"]}

    @app.post("/ask")
    def ask(body:Question,owner:str=Depends(identity)):
        context=retrieve(body.question,corpus)
        try:
            answer=validate_answer(generate(body.question,context),context,MIN_SOURCES)
        except (ValueError,RuntimeError):
            raise HTTPException(502,"answer provider failed validation") from None
        return {"answer":answer,"retrieved":list(context),"prompt":"cited-v1"}

    return app


def from_env():
    import os
    from generation import generator
    model=json.loads(Path("model.json").read_text())
    return create_app(os.environ["DATABASE_URL"],{os.environ["SERVICE_TOKEN"]:"operator"},model,generator)
