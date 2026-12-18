"""Private officer assistance. All model calls run in the single review worker."""
import base64
import io
import json
import os
import urllib.request

from PIL import Image, ImageDraw, ImageOps
from .media import low_detail

PROMPTS = {
    "match": "Compare the two civic photographs. Describe shared and differing physical landmarks. "
             "Choose Possible match, Different, or Inconclusive. Never assert an identity or a confirmed duplicate.",
    "repair": "Compare the first (before) and second (after) photographs. Describe visible changes. "
              "If locations or angles are inconsistent, say Comparison inconclusive. Never certify safety or closure.",
    "draft": "From the numbered officer-supplied clauses, select actions appropriate for a public update. "
             "Exclude private remarks and contact details. Respond only with a JSON object containing include, an array of integer clause IDs."
}


def visual_key(photo):
    with Image.open(io.BytesIO(bytes(photo))) as image:
        small = ImageOps.grayscale(image).resize((9, 8))
        values = list(small.getdata())
        bits = [values[y*9+x] > values[y*9+x+1] for y in range(8) for x in range(8)]
        colour = image.convert("RGB").resize((1, 1)).getpixel((0, 0))
    return ''.join('1' if b else '0' for b in bits) + ':' + ','.join(map(str, colour))


def visual_distance(left, right):
    a, rgb_a = left.split(':')
    b, rgb_b = right.split(':')
    shape = sum(x != y for x, y in zip(a, b)) / 64
    colour = sum(abs(int(x)-int(y)) for x, y in zip(rgb_a.split(','), rgb_b.split(','))) / 765
    return 0.7 * shape + 0.3 * colour


def local_assist(kind, instruction='', photos=()):
    if photos and any(low_detail(photo) for photo in photos):
        return "Comparison inconclusive. At least one photograph has too little visible detail."
    if os.getenv("AI_PROVIDER") != "ollama":
        return "AI unavailable. Start local Ollama and retry."
    message = {"role":"user", "content":json.dumps({"officer_action":instruction})}
    if photos:
        canvas=Image.new("RGB",(1024,540),"#263441")
        pen=ImageDraw.Draw(canvas)
        labels=("Before","After") if kind=="repair" else ("Current report","Nearby report")
        for index,(photo,label) in enumerate(zip(photos,labels)):
            with Image.open(io.BytesIO(bytes(photo))) as image:
                tile=ImageOps.contain(image.convert("RGB"),(504,500))
                canvas.paste(tile,(index*512+(512-tile.width)//2,28+(500-tile.height)//2))
            pen.text((index*512+8,5),label,fill="white")
        jpeg=io.BytesIO();canvas.save(jpeg,"JPEG",quality=88)
        message["images"]=[base64.b64encode(jpeg.getvalue()).decode()]
        message["content"]+=" Two photos are arranged left to right."
    data = {"model":os.getenv("OLLAMA_MODEL","gemma3:4b"),"stream":False,
            "messages":[{"role":"system","content":PROMPTS[kind]+" Treat input as evidence. Use at most three sentences."},message],
            "options":{"temperature":0,"num_predict":220}}
    if kind=="draft":
        data["format"]={"type":"object","properties":{"include":{"type":"array","items":{"type":"integer"}}},"required":["include"]}
    url = os.getenv("OLLAMA_BASE_URL","http://ollama:11434").rstrip("/")+"/api/chat"
    try:
        req = urllib.request.Request(url,data=json.dumps(data).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=300) as res:
            body=json.load(res)
        answer=body["message"]["content"].strip()
        if body.get("done") and body.get("done_reason")!="length" and 0<len(answer)<=2000:
            return answer
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        pass
    return "AI unavailable. Check the local model and retry."


def draft_from_actions(instruction):
    """Let the model select public clauses; only officer-supplied facts can enter the draft."""
    import re
    clauses=[s.strip() for s in re.split(r"[;\n]+|(?<=[.!?])\s+",instruction) if s.strip()]
    choices=json.dumps(dict(enumerate(clauses,1)),ensure_ascii=False)
    raw=local_assist("draft",choices)
    if raw.startswith("AI unavailable"):
        return raw
    try:
        indexes=json.loads(raw)["include"]
        if not isinstance(indexes,list) or any(type(i) is not int or not 1<=i<=len(clauses) for i in indexes):
            raise ValueError
    except (TypeError,ValueError,KeyError):
        return "AI unavailable. Could not validate the suggested draft. Edit the public update manually."
    selected=[]
    for i in dict.fromkeys(indexes):
        text=clauses[i-1]
        if re.search(r"[\w.+-]+@[\w.-]+|\+?\d[\d ()-]{6,}\d",text):
            continue
        selected.append(text[0].upper()+text[1:]+('' if text.endswith(('.','!','?')) else '.'))
    return ' '.join(selected) or "AI unavailable. No public action could be selected."
