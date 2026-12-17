"""
ABSA evaluation on REAL Greek posts (feedback of the work supervisor, 3δ): YouTube comments on Greek hair-care videos,
collected through the official YouTube Data API v3. Evaluating ABSA on posts that an LLM of the same family generated
is circular; these comments are written by people.

  collect  PYTHONPATH=. python3proj evaluation/absa_youtube.py collect [--n 150]
           -> evaluation/absa_real/youtube_comments.json. Search Greek hair-care videos (relevanceLanguage=el,
              regionCode=GR), read their top-level comments, keep Greek comments of 5-80 words that talk about hair /
              products, at most PER_VIDEO per video; comments that name one of the five tracked brands first, then a
              random fill to N (seed 20261129). No author names or channel ids are stored; @mentions become @user;
              comments with health information are dropped. Needs YOUTUBE_API_KEY in .env (~1,400 of 10,000 units/day).
  analyze  PYTHONPATH=. python3proj evaluation/absa_youtube.py analyze
           -> evaluation/absa_real/youtube_absa_system.json: the system's ABSA (Krikri irony analysis + GPT-4o-mini
              aspects) for every comment, WITHOUT writing to social_db. Needs Ollama running with the krikri model:
              it stops if Krikri is not reachable (a neutral fallback would silently distort the evaluation).
  make     -> evaluation/ABSA_YouTube_labelling.xlsx: BLIND labelling file (the system's sentiment labels are not in it),
              same columns and instructions as evaluation/ABSA_labelling.xlsx.
  score    -> evaluation/ABSA_YouTube_evaluation.xlsx: post sentiment accuracy / macro-F1, irony, aspect extraction
              precision / recall / F1, topic accuracy, aspect sentiment accuracy / macro-F1.
"""
import html
import json
import os
import random
import re
import sys
import time
from collections import Counter

import requests
from dotenv import dotenv_values

OUT_DIR = "evaluation/absa_real"
RAW = f"{OUT_DIR}/youtube_comments.json"
SYSTEM = f"{OUT_DIR}/youtube_absa_system.json"
LABEL_FILE = "evaluation/ABSA_YouTube_labelling.xlsx"
EVAL_FILE = "evaluation/ABSA_YouTube_evaluation.xlsx"
SET, MODE = 1, "trust"


def use_set(n: int, mode: str) -> None:
    """
    Set 1 (150 comments) became the DEVELOPMENT set: its error analysis motivated the irony change (30/11).
    Set 2 = new videos only (none of set 1's), the test set on which old ('trust') and new ('verify') are compared.
    The original set-1 analysis is the 'trust' run (youtube_absa_system.json).
    """
    global RAW, SYSTEM, LABEL_FILE, EVAL_FILE, SET, MODE
    SET, MODE = n, mode
    tag = "" if n == 1 else f"_set{n}"
    RAW = f"{OUT_DIR}/youtube_comments{tag}.json"
    SYSTEM = f"{OUT_DIR}/youtube_absa_system{tag}{'' if mode == 'trust' else '_' + mode}.json"
    LABEL_FILE = f"evaluation/ABSA_YouTube_labelling{tag}.xlsx"
    EVAL_FILE = f"evaluation/ABSA_YouTube_evaluation{tag}_{mode}.xlsx"
API = "https://www.googleapis.com/youtube/v3"
SEED, PER_VIDEO = 20261129, 12
# The brands of the study and the searches that name them live in a local, git-ignored file
# (evaluation/absa_youtube_brands.json), so the published code names no brand; without that file the collector
# uses only the generic hair-care searches below.
_LOCAL = "evaluation/absa_youtube_brands.json"
_CFG = json.load(open(_LOCAL, encoding="utf-8")) if os.path.exists(_LOCAL) else {}
BRANDS = _CFG.get("brands", [])
QUERIES = _CFG.get("queries") or [
    "σαμπουάν κριτική", "μάσκα μαλλιών κριτική", "αγαπημένα προϊόντα μαλλιών", "ρουτίνα περιποίησης μαλλιών",
    "προϊόντα μαλλιών σούπερ μάρκετ", "conditioner κριτική ελληνικά", "λάδι μαλλιών κριτική", "ξηρά μαλλιά προϊόντα",
]
# extra searches for the test set (set 2): other hair-care subjects, so that enough new videos are found
QUERIES_TEST = _CFG.get("queries_test") or [
    "βαφή μαλλιών κριτική", "σγουρά μαλλιά προϊόντα", "σαμπουάν πιτυρίδα", "σαμπουάν τριχόπτωση κριτική",
    "μωβ σαμπουάν ξανθά μαλλιά", "λάδι argan μαλλιά", "haul καλλυντικά μαλλιών", "αγαπημένα μαλλιά μήνα",
    "αφρός μαλλιών κριτική", "θερμοπροστασία μαλλιών", "ξηρό σαμπουάν κριτική",
]
_NEVER = r"(?!x)x"                    # a pattern that matches nothing, when no brands are configured
# a comment must talk about hair care or products (word stems, Greek and Latin), or name one of the brands
_TOPIC = re.compile(r"μαλλ|σαμπουάν|σαμπουαν|μάσκα|μασκα|conditioner|κοντίσιονερ|μαλακτικ|λάδι|λαδι|προϊόν|προιον|"
                    r"μυρ[ιί]ζ|μυρωδ|άρωμα|αρωμα|τιμή|τιμη|ευρώ|ευρω|ακριβ|φθην|συσκευασ|συστατικ|αγόρασ|αγορασ|"
                    r"δοκίμασ|δοκιμασ|πιτυρίδ|πιτυριδ|ψαλίδα|ψαλιδα|φριζ|τρίχ|τριχ|"
                    + _CFG.get("topic_brand_pattern", _NEVER), re.I)
_GREEK = re.compile(r"[Ͱ-Ͽἀ-῿]")
_LATIN = re.compile(r"[A-Za-z]")
# sensitive personal data (health) is never kept, even without the author's name
_SENSITIVE = re.compile(r"καρκιν|χημειοθεραπ|ακτινοβολ|κορτιζ|covid|κορον[οω]|εγκυμ|θυρεοειδ|ορμον|κατάθλιψ|καταθλιψ|"
                        r"ψυχίατρ|ψυχιατρ|διαβήτ|διαβητ", re.I)
_BRAND = re.compile(_CFG.get("brand_pattern", _NEVER), re.I)


def _key():
    k = dotenv_values(".env").get("YOUTUBE_API_KEY") or os.environ.get("YOUTUBE_API_KEY")
    if not k:
        sys.exit("YOUTUBE_API_KEY missing in .env")
    return k


def _get(path, **params):
    for attempt in range(3):
        r = requests.get(f"{API}/{path}", params=params, timeout=30)
        if r.status_code == 200:
            return r.json()
        if r.status_code in (403, 404) and "commentsDisabled" in r.text:
            return {"items": []}
        if r.status_code >= 500:
            time.sleep(2 * (attempt + 1))
            continue
        # never print the request URL: it carries the key
        raise RuntimeError(f"YouTube API {path}: HTTP {r.status_code}: {r.json().get('error', {}).get('message', '')[:200]}")
    raise RuntimeError(f"YouTube API {path}: repeated server errors")


def clean(text: str) -> str:
    text = re.sub(r"https?://\S+", "", text or "")
    text = re.sub(r"@[\w.\-]+", "@user", text)
    text = re.sub(r"\b(insta(?:gram)?|ig|tiktok|fb)\s*[:\-]\s*[\w.\-]+", r"\1: @user", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


def keep(text: str) -> bool:
    words = text.split()
    if not 5 <= len(words) <= 80:
        return False
    g, l = len(_GREEK.findall(text)), len(_LATIN.findall(text))
    if g < 0.6 * (g + l) or g < 15:                       # Greek comments only (Greeklish excluded)
        return False
    if _SENSITIVE.search(text):
        return False
    return bool(_TOPIC.search(text))


def collect(n=150, force=False):
    # search results change from day to day: the collected set is the evaluation set and is never replaced silently
    if os.path.exists(RAW) and not force:
        sys.exit(f"{RAW} exists (the frozen evaluation set). Use --force to collect a new one.")
    key = _key()
    os.makedirs(OUT_DIR, exist_ok=True)
    videos = {}
    for q in QUERIES + (QUERIES_TEST if SET != 1 else []):
        res = _get("search", part="snippet", q=q, type="video", maxResults=10, relevanceLanguage="el",
                   regionCode="GR", key=key)
        for it in res.get("items", []):
            vid = it["id"].get("videoId")
            if vid and vid not in videos:
                videos[vid] = html.unescape(it["snippet"]["title"])
    if SET != 1:                                          # a test set shares no video with the development set
        dev = json.load(open(f"{OUT_DIR}/youtube_comments.json", encoding="utf-8"))
        for vid in {c["video_id"] for c in dev}:
            videos.pop(vid, None)
    print(f"{len(videos)} videos from {len(QUERIES)} searches")
    rnd = random.Random(SEED)
    pool, seen = [], set()
    for vid, title in videos.items():
        res = _get("commentThreads", part="snippet", videoId=vid, maxResults=100, order="relevance",
                   textFormat="plainText", key=key)
        kept = []
        for it in res.get("items", []):
            top = it["snippet"]["topLevelComment"]
            sn = top["snippet"]
            text = clean(sn.get("textOriginal") or sn.get("textDisplay") or "")
            norm = re.sub(r"\W+", "", text.lower())
            if norm in seen or not keep(text):
                continue
            seen.add(norm)
            kept.append({"comment_id": top["id"], "video_id": vid, "video_title": title,
                         "published": (sn.get("publishedAt") or "")[:10], "likes": sn.get("likeCount", 0), "text": text})
        rnd.shuffle(kept)
        pool += kept[:PER_VIDEO]
    # comments that name one of the five tracked brands first (the platform's use case), then a random fill
    rnd.shuffle(pool)
    branded = [c for c in pool if _BRAND.search(c["text"])]
    sample = (branded + [c for c in pool if not _BRAND.search(c["text"])])[:n]
    rnd.shuffle(sample)
    for i, c in enumerate(sample, 1):
        c["id"] = f"YT{i:03d}"
    json.dump(sample, open(RAW, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{RAW}: {len(sample)} comments (pool {len(pool)}; {len(branded)} name a tracked brand), "
          f"from {len({c['video_id'] for c in sample})} videos")


def _with_retry(fn, label, wait=30, max_wait=3 * 3600):
    """The internet may drop for a while (laptop offline): wait and try again instead of stopping."""
    waited = 0
    while True:
        try:
            return fn()
        except Exception as e:
            if waited >= max_wait:
                raise
            print(f"  {label}: {type(e).__name__} ({str(e)[:80]}), waiting {wait}s for the connection...", flush=True)
            time.sleep(wait)
            waited += wait


def analyze():
    from dotenv import load_dotenv
    load_dotenv()                                         # OPENAI_API_KEY for the GPT-4o-mini stage
    import ollama
    from social.agents.absa_analyzer import analyze_aspects
    from social.agents.krikri_analyzer import analyze_with_krikri
    try:
        names = [m.get("model") or m.get("name") for m in ollama.list().get("models", [])]
    except Exception as e:
        sys.exit(f"Ollama is not running ({e}). Start it (Ollama app or `ollama serve`) and run again.")
    if not any(str(m).startswith("krikri") for m in names):
        sys.exit(f"The krikri model is not in Ollama ({names}).")
    comments = json.load(open(RAW, encoding="utf-8"))
    done = {r["id"]: r for r in json.load(open(SYSTEM, encoding="utf-8"))} if os.path.exists(SYSTEM) else {}
    for i, c in enumerate(comments, 1):
        if c["id"] in done:
            continue
        k = analyze_with_krikri(c["text"])
        if (k.cultural_notes or "").startswith("Analysis failed"):
            sys.exit(f"{c['id']}: Krikri failed ({k.cultural_notes}); fix Ollama and run again (finished comments are kept).")
        a = _with_retry(lambda: analyze_aspects(c["text"], k, BRANDS, irony_mode=MODE), c["id"])
        done[c["id"]] = {"id": c["id"], "overall_sentiment": a.overall_sentiment, "overall_score": a.overall_score,
                         "is_ironic": bool(a.is_ironic), "brand": a.brand_mentioned,
                         "aspects": [{"aspect_key": f"{c['id']}-{j}", "topic": x.topic, "aspect_term": x.aspect_term,
                                      "opinion_term": x.opinion_term, "sentiment": x.sentiment}
                                     for j, x in enumerate(a.aspects, 1)]}
        tmp = SYSTEM + ".tmp"                             # atomic save: a stop during the write cannot corrupt it
        json.dump(list(done.values()), open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, SYSTEM)
        print(f"  {i}/{len(comments)} {c['id']}: {a.overall_sentiment}, {len(a.aspects)} aspects", flush=True)
    print(f"{SYSTEM}: {len(done)} comments analysed")


def make():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    comments = json.load(open(RAW, encoding="utf-8"))
    # the test set (posts only) can be labelled before the system has run: the file is blind anyway
    system = {r["id"]: r for r in json.load(open(SYSTEM, encoding="utf-8"))} if SET == 1 else {}
    missing = [c["id"] for c in comments if c["id"] not in system] if SET == 1 else []
    if missing:
        sys.exit(f"{len(missing)} comments not analysed yet: run `analyze` first.")
    head, fill = PatternFill("solid", fgColor="E7E6E6"), PatternFill("solid", fgColor="FFF2CC")
    wb = Workbook()
    ins = wb.active
    ins.title = "Instructions"
    for line in [
        f"ABSA labelling on REAL comments: {len(comments)} Greek YouTube comments on hair-care videos. "
        "Fill only the yellow columns; use the drop-down lists.",
        "",
        "Sheet 'Posts' (one row per comment):",
        "  True sentiment: what the author REALLY means (positive / negative / neutral). Irony counts.",
        "  Ironic: yes if the comment is ironic or sarcastic, else no.",
        "  Missed aspects: how many aspects the author talks about that are NOT listed for this comment in 'Aspects'.",
        "",
        "Sheet 'Aspects' (one row per aspect the system extracted):",
        "  Aspect correct: yes if the author really talks about this aspect of a product / brand.",
        "  Topic correct: yes if the topic (pricing, quality, packaging, scent, ingredients, availability, "
        "customer_service, brand_image) fits.",
        "  True sentiment: the sentiment the author expresses about THIS aspect. If 'Aspect correct' is no, leave the rest empty.",
        "",
        "The system's sentiment labels are deliberately not shown. When finished, save and run:",
        "  PYTHONPATH=. python3proj evaluation/absa_youtube.py score",
    ]:
        ins.append([line])
    ins.column_dimensions["A"].width = 140
    ins["A1"].font = Font(bold=True)
    ps = wb.create_sheet("Posts")
    ps.append(["id", "Video", "Comment", "True sentiment", "Ironic", "Missed aspects"])
    for c in comments:
        ps.append([c["id"], c["video_title"][:60], c["text"], None, None, None])
    if SET != 1:                                          # the test set measures post sentiment and irony only
        ps.column_dimensions["F"].hidden = True
        for col, w in zip("ABCDE", [8, 28, 90, 15, 9]):
            ps.column_dimensions[col].width = w
        for cell in ps[1]:
            cell.font, cell.fill = Font(bold=True), head
        for r in range(2, ps.max_row + 1):
            for col in "DE":
                ps[f"{col}{r}"].fill = fill
            for cell in ps[r]:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        ps.freeze_panes = "A2"
        dvs, dvy = DataValidation(type="list", formula1='"positive,negative,neutral"', allow_blank=True), \
            DataValidation(type="list", formula1='"yes,no"', allow_blank=True)
        ps.add_data_validation(dvs); ps.add_data_validation(dvy)
        dvs.add(f"D2:D{ps.max_row}"); dvy.add(f"E2:E{ps.max_row}")
        wb.save(LABEL_FILE)
        print(f"{LABEL_FILE}: {len(comments)} comments (posts only)")
        return
    asp = wb.create_sheet("Aspects")
    asp.append(["aspect_key", "id", "Topic (system)", "Aspect words (system)", "Opinion words (system)",
                "Aspect correct", "Topic correct", "True sentiment"])
    for c in comments:
        for x in system[c["id"]]["aspects"]:
            asp.append([x["aspect_key"], c["id"], x["topic"], x["aspect_term"], x["opinion_term"], None, None, None])
    for sh, widths, yellow in ((ps, [8, 28, 90, 15, 9, 14], "DEF"), (asp, [11, 8, 16, 30, 40, 14, 13, 15], "FGH")):
        for col, w in zip("ABCDEFGH", widths):
            sh.column_dimensions[col].width = w
        for cell in sh[1]:
            cell.font, cell.fill = Font(bold=True), head
        for r in range(2, sh.max_row + 1):
            for col in yellow:
                sh[f"{col}{r}"].fill = fill
            for cell in sh[r]:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        sh.freeze_panes = "A2"
    dv = lambda f: DataValidation(type="list", formula1=f, allow_blank=True)
    s1, y1, s2, y2 = dv('"positive,negative,neutral"'), dv('"yes,no"'), dv('"positive,negative,neutral"'), dv('"yes,no"')
    n1 = DataValidation(type="whole", operator="between", formula1="0", formula2="10", allow_blank=True)
    for v in (s1, y1, n1):
        ps.add_data_validation(v)
    s1.add(f"D2:D{ps.max_row}"); y1.add(f"E2:E{ps.max_row}"); n1.add(f"F2:F{ps.max_row}")
    asp.add_data_validation(s2); asp.add_data_validation(y2)
    y2.add(f"F2:G{max(2, asp.max_row)}"); s2.add(f"H2:H{max(2, asp.max_row)}")
    wb.save(LABEL_FILE)
    print(f"{LABEL_FILE}: {len(comments)} comments, {asp.max_row - 1} aspects")


def score():
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font
    from evaluation.absa_labelling import SENT, _f1
    wb = load_workbook(LABEL_FILE, data_only=True)
    posts = [r for r in wb["Posts"].iter_rows(min_row=2, values_only=True) if r[0] and r[3]]
    aspects = ([r for r in wb["Aspects"].iter_rows(min_row=2, values_only=True) if r[0] and r[5]]
               if "Aspects" in wb.sheetnames else [])
    if not posts:
        sys.exit("No labelled comments yet.")
    system = {r["id"]: r for r in json.load(open(SYSTEM, encoding="utf-8"))}
    sys_asp = {x["aspect_key"]: x["sentiment"] for r in system.values() for x in r["aspects"]}
    norm = lambda v: str(v or "").strip().lower()
    gold_p, pred_p = [norm(r[3]) for r in posts], [norm(system[r[0]]["overall_sentiment"]) for r in posts]
    acc_p, f1_p, per_p = _f1(gold_p, pred_p)
    ironic = [norm(r[4]) == "yes" for r in posts]
    sys_iron = [bool(system[r[0]]["is_ironic"]) for r in posts]
    irony_tp = sum(a and b for a, b in zip(ironic, sys_iron))
    acc_iron = sum(g == p for g, p, i in zip(gold_p, pred_p, ironic) if i) / max(1, sum(ironic))
    correct = [r for r in aspects if norm(r[5]) == "yes"]
    missed = sum(int(r[5]) for r in posts if isinstance(r[5], (int, float)))
    missed_filled = any(isinstance(r[5], (int, float)) for r in posts)
    prec = len(correct) / max(1, len(aspects))
    rec = len(correct) / max(1, len(correct) + missed)
    f1_ext = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    topic_acc = sum(norm(r[6]) == "yes" for r in correct) / max(1, len(correct))
    sent_rows = [r for r in correct if norm(r[7]) in SENT]
    acc_a, f1_a, per_a = _f1([norm(r[7]) for r in sent_rows], [norm(sys_asp.get(r[0])) for r in sent_rows])
    rows = [
        [f"ABSA evaluation on real YouTube comments (set {SET}, irony mode '{MODE}')",
         f"{len(posts)} comments, {len(aspects)} extracted aspects labelled"],
        ["Post sentiment: accuracy", f"{100 * acc_p:.1f}%"],
        ["Post sentiment: macro-F1", f"{100 * f1_p:.1f}%"],
        ["Ironic comments (labeller)", f"{sum(ironic)}; system flagged {sum(sys_iron)}, of which correct {irony_tp} "
                                       f"(precision {100 * irony_tp / max(1, sum(sys_iron)):.0f}%, "
                                       f"recall {100 * irony_tp / max(1, sum(ironic)):.0f}%)"],
        ["Post sentiment accuracy on comments with an opinion (gold positive/negative)",
         f"{100 * sum(a == b for a, b in zip(gold_p, pred_p) if a != 'neutral') / max(1, sum(a != 'neutral' for a in gold_p)):.1f}%"],
        ["Post sentiment accuracy on ironic comments", f"{100 * acc_iron:.1f}%" if sum(ironic) else "- (none)"],
        ["Aspect extraction: precision", f"{100 * prec:.1f}% ({len(correct)}/{len(aspects)})"],
        ["Aspect extraction: recall", f"{100 * rec:.1f}% ({missed} aspects missed)" if missed_filled else "not measured"],
        ["Aspect extraction: F1", f"{100 * f1_ext:.1f}%" if missed_filled else "not measured"],
        ["Topic assignment accuracy (correct aspects)", f"{100 * topic_acc:.1f}%"],
        ["Aspect sentiment: accuracy", f"{100 * acc_a:.1f}% ({len(sent_rows)} aspects)"],
        ["Aspect sentiment: macro-F1", f"{100 * f1_a:.1f}%"],
    ]
    out = Workbook()
    s = out.active
    s.title = "Summary"
    for r in rows:
        s.append(r)
    s.append([])
    s.append(["Per class", "Post P / R / F1 (n)", "Aspect P / R / F1 (n)"])
    fmt = lambda t: f"{100 * t[0]:.0f} / {100 * t[1]:.0f} / {100 * t[2]:.0f} ({t[3]})"
    for l in SENT:
        s.append([l, fmt(per_p[l]), fmt(per_a[l])])
    s["A1"].font = Font(bold=True)
    for col, w in zip("ABC", (48, 40, 30)):
        s.column_dimensions[col].width = w
    cm = out.create_sheet("Confusion (posts)")
    cm.append(["gold \\ system"] + SENT)
    cnt = Counter(zip(gold_p, pred_p))
    for g in SENT:
        cm.append([g] + [cnt[(g, p)] for p in SENT])
    out.save(EVAL_FILE)
    for r in rows:
        print(r)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    use_set(int(sys.argv[sys.argv.index("--set") + 1]) if "--set" in sys.argv else 1,
            sys.argv[sys.argv.index("--mode") + 1] if "--mode" in sys.argv else "trust")
    if cmd == "collect":
        collect(int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 150, force="--force" in sys.argv)
    else:
        {"analyze": analyze, "make": make, "score": score}.get(cmd, lambda: print(__doc__))()
