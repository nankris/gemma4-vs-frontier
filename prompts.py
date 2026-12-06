"""Builds one prompt per category (all items batched, identical for every model)."""
import json, os
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks")
def load(n): return json.load(open(f"{T}/{n}.json"))
HEAD = "You are helping an engineer who writes a technical newsletter. Do not run any tools or commands; answer from the text below only.\n\n"
def qc(only=None):
    items = [i for i in load("qc") if only is None or i["id"] == only]; s = HEAD + ("Task: fact-check each post below. The summary at the top of each post (the part before the first '## ' heading) "
        "may contain numbers that contradict the detailed sections later in the same post. For each post, list every number in the top summary "
        "that contradicts the later sections. If none, return an empty list. Only report clear contradictions, not style issues.\n"
        "Return ONLY a JSON object, no prose, no code fences: " + ('{"qc1": [{"wrong": "<number as written in the summary>", "correct": "<number from later sections>"}], "qc2": [...], ...}' if only is None else '{"%s": [{"wrong": "<number as written in the summary>", "correct": "<number from later sections>"}]}' % only) + "\n\n")
    for it in items: s += f"##### POST {it['id']} #####\n{it['text']}\n\n"
    return s
def leak():
    items = load("leak"); s = HEAD + ("Task: these paragraphs are about to be published. Find every leak: internal experiment IDs (codes like '125b' or "
        "phrases like 'experiment 118' / 'run 77c' that only mean something inside my lab notes) and raw local file paths (like '/home/x/y.json', "
        "'results/foo/bar.csv', '~/dir/file'). Model names, hardware, numbers, dataset names and URLs are NOT leaks.\n"
        "Return ONLY a JSON object, no prose, no code fences: {\"leak1\": [\"<exact leaked string>\", ...], \"leak2\": [...], ...}\n\n")
    for it in items: s += f"##### TEXT {it['id']} #####\n{it['text']}\n\n"
    return s
def extract():
    items = load("extract"); s = HEAD + ("Task: extract metadata from each post. Return ONLY a JSON object, no prose, no code fences, keyed by post id, where each value has EXACTLY these keys:\n"
        "  \"title\": string, the text of the single '# ' heading, exactly as written (without '# ');\n"
        "  \"section_headings\": array of strings, every '## ' heading in order, exactly as written (without '## ');\n"
        "  \"image_count\": integer, number of '[[IMAGE' markers;\n"
        "  \"first_bold_number\": string, the text inside the first **bold** span that contains a digit and is at most 40 characters long, exactly as written;\n"
        "  \"has_source_code_section\": boolean, true if any '## ' heading starts with 'Source code'.\n"
        "Example shape: {\"ex1\": {\"title\": \"...\", \"section_headings\": [\"...\"], \"image_count\": 2, \"first_bold_number\": \"...\", \"has_source_code_section\": false}, ...}\n\n")
    for it in items: s += f"##### POST {it['id']} #####\n{it['text']}\n\n"
    return s
def coding():
    items = load("coding"); s = HEAD + ("Task: implement each Python function below exactly to its spec (Python 3.10+, standard library only). "
        "Return ONE Python code block containing all five functions and any imports, nothing else.\n\n")
    for it in items: s += f"# {it['id']}\n{it['spec']}\n\n"
    return s
def longctx():
    d = load("longctx"); s = HEAD + ("Below are six articles. Answer each question with the single number stated in the articles (no units, no % sign). "
        "Return ONLY a JSON object, no prose, no code fences: {\"q1\": <number>, \"q2\": <number>, ...}\n\n" + d["doc"] + "\n\n##### QUESTIONS #####\n")
    for q in d["questions"]: s += f"{q['qid']}: {q['q']}\n"
    return s
CATS = {"qc": qc, "leak": leak, "extract": extract, "coding": coding, "longctx": longctx}

def longctx_b():
    d = load("longctx_b"); s = HEAD + ("Below are five articles. Answer each question with the single number stated in the articles (no units, no % sign). "
        "Return ONLY a JSON object, no prose, no code fences: {\"q1\": <number>, \"q2\": <number>, ...}\n\n" + d["doc"] + "\n\n##### QUESTIONS #####\n")
    for q in d["questions"]: s += f"{q['qid']}: {q['q']}\n"
    return s
CATS["longctx_b"] = longctx_b
