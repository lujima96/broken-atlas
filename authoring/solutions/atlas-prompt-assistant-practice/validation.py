import json


def parse_reading(raw, maximum):
    try:
        obj = json.loads(raw)
    except (TypeError, ValueError):
        raise ValueError("invalid JSON") from None
    if not isinstance(obj,dict) or set(obj)!={"station","charge"}:
        raise ValueError("wrong fields")
    station, charge = obj["station"], obj["charge"]
    if not isinstance(station,str) or not 1<=len(station.strip())<=40:
        raise ValueError("invalid station")
    if type(charge) is not int or not 0<=charge<=maximum:
        raise ValueError("invalid charge")
    return {"station":station.strip(),"charge":charge}


def response_text(response):
    if response.get("status")!="completed":
        raise ValueError("incomplete response")
    parts=[]
    for item in response.get("output",[]):
        if item.get("type")=="message":
            for part in item.get("content",[]):
                if part.get("type")=="refusal":
                    raise ValueError("provider refusal")
                if part.get("type")=="output_text":
                    parts.append(part["text"])
    if not parts:
        raise ValueError("missing text")
    return "".join(parts)
