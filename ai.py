import json, os
from concurrent.futures import ThreadPoolExecutor
import requests

def openai_content(parts):
    return [{"type": "text", "text": v} if t == "text" else
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + v}} for t, v in parts]

def chat(url, key, model, prompt):
    r = requests.post(url, headers={"Authorization": f"Bearer {key}"}, timeout=240,
                      json={"model": model, "messages": [{"role": "user", "content": openai_content(prompt)}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def chatgpt(p, k):
    return chat("https://api.openai.com/v1/chat/completions", k, os.getenv("OPENAI_MODEL", "gpt-6.2-sol"), p)

def deepseek(p, k):
    return chat("https://api.deepseek.com/chat/completions", k, os.getenv("DEEPSEEK_MODEL", "deepseek-flash"), p)

def claude(p, k):
    r = requests.post("https://api.anthropic.com/v1/messages", timeout=240,
        headers={"x-api-key": k, "anthropic-version": "2023-06-01"},
        json={"model": os.getenv("CLAUDE_MODEL", "claude-sonnet-5-6"), "max_tokens": 12000,
              "messages": [{"role": "user", "content": [
            {"type": "text", "text": v} if t == "text" else
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": v}}
            for t, v in p]}]})
    r.raise_for_status()
    return "".join(b.get("text", "") for b in r.json()["content"])

def gemini(p, k):
    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": k}, timeout=240, json={"contents": [{"parts": [
            {"text": v} if t == "text" else {"inline_data": {"mime_type": "image/jpeg", "data": v}}
            for t, v in p]}]})
    r.raise_for_status()
    return "".join(x.get("text", "") for x in r.json()["candidates"][0]["content"]["parts"])

AIS = {"Claude": (claude, "ANTHROPIC_API_KEY"), "ChatGPT": (chatgpt, "OPENAI_API_KEY"),
       "Gemini": (gemini, "GEMINI_API_KEY"), "DeepSeek": (deepseek, "DEEPSEEK_API_KEY")}

def parse(text):
    days = json.loads(text[text.index("{"):text.rindex("}") + 1])["days"]
    if len(days) != 5:
        raise ValueError("AI did not return 5 days")
    return days

def generate(topic, lessons, example):
    photos = []
    for l in lessons:
        for img in l.pop("images", []):
            photos += [("text", f"Photo of questions for {l['day']}:"), ("img", img)]
    prompt = f"""You are an expert Grade 6 mathematics curriculum designer.
Write an academic weekly lesson plan in clear, simple English. Weekly topic: {topic}.
Lessons, Sunday to Thursday, with the teacher's notes and examples:
{json.dumps(lessons, ensure_ascii=False)}
Follow each day's lesson and examples exactly. Read the questions in the attached photos and use them in that day's guided practice and assessment. If something is unreadable, write [check photo] instead of guessing. Never invent textbook page numbers.
Return ONLY JSON: {{"days":[5 objects]}}, each with string keys:
objectives: "Topic: ...", "By the end of this lesson, students will be able to:", then 3 SMART Bloom's "- " bullets
materials: "# Material:", bullets, "# Methods:", bullets
sequence (25 mins): "# A. Introduction & Hook", "# B. Direct Instruction / Content", "# C. Guided Practice", each with bullets
assessment (5 mins): "# Formative Check:", bullets
closure (5 mins): "# Homework:", bullets
Lines are separated by \\n. Headings start with "# ", bullets with "- ". Be concise so each day fits one page.
Style example from this teacher:
{example}"""
    active = {n: (f, os.getenv(e)) for n, (f, e) in AIS.items() if os.getenv(e)}
    if not active:
        raise ValueError("Add at least one API key in the .env file")
    drafts, errors = {}, []
    with ThreadPoolExecutor(4) as pool:
        jobs = {n: pool.submit(f, [("text", prompt)] + photos, k) for n, (f, k) in active.items()}
        for n, job in jobs.items():
            try:
                drafts[n] = parse(job.result())
            except Exception as e:
                errors.append(f"{n}: {type(e).__name__}")
    if not drafts:
        raise ValueError("All AIs failed. " + ", ".join(errors))
    days = next(iter(drafts.values()))
    if len(drafts) > 1:
        merge = prompt + "\n\nCombine the best of these drafts, fix any math mistakes, same JSON format:\n" + json.dumps(drafts)
        for n in drafts:
            try:
                f, k = active[n]
                days = parse(f([("text", merge)] + photos, k))
                break
            except Exception as e:
                errors.append(f"{n} merge: {type(e).__name__}")
    return days, list(drafts), errors
