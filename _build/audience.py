"""Who attends, for /sponsorship and /sponsor/ (2027-01-02).

The shares come from _build/attendee_stats.json. Badger writes that file by itself when an event has finished and at
least once a week (audience/ in the badger repo): people at this brand's finished events who gave a job title and a
company, each counted once, students left out. Never typed in by hand. The topics are counted here, from the talks.
"""
import csv
import glob
import json
import os
import re

from site_stats import _live

TOPICS = {
    "Agents & Automation":          ['agent', 'agentic', 'autonomous agent', 'orchestrat', 'multi-agent', 'autonom'],
    "Applied / Product AI":         ['product', 'ux', 'user interface', 'human-in-the-loop', 'coaching', 'application'],
    "Production & Reliability":     ['production', 'reliability', 'failure', 'incident', 'on-call', 'slo', 'sla', 'resilience'],
    "LLM Infrastructure & Cost":    ['infrastructure', 'gpu', 'cluster', 'cost', 'capacity', 'compute', 'latency', 'throughput'],
    "RAG & Retrieval":              ['rag', 'retrieval', 'knowledge graph', 'graphrag', 'vector search', 'retriev'],
    "LLM Evaluation & Testing":     ['evaluat', 'benchmark', 'testing', 'evals', 'verification', 'hallucin'],
    "Open Source & Edge":           ['open.source', 'open source', 'edge', 'on.prem', 'private.*llm', 'local model', 'self-host'],
    "Prompt & Context Engineering": ['prompt', 'context engineering', 'context window', 'few-shot', 'system prompt'],
    "Multimodal & Specialized AI":  ['multimodal', 'vision', 'vlm', 'voice', 'neural', 'wearable', 'medical', 'healthcare', 'radiolog'],
    "AI Ethics & Governance":       ['ethics', 'ai act', 'regulation', 'governance', 'bias', 'responsible', 'safety'],
    "Fine-tuning & Training":       ['fine-tun', 'finetuning', 'grpo', 'rlhf', 'training', 'distillat', 'reinforcement'],
    "AI Security":                  ['security', 'secure', 'vulnerab', 'attack', 'prompt injection', 'malicious'],
    "MLOps & Observability":        ['mlops', 'observabil', 'monitor', 'tracing', 'opentelemetry', 'telemetry', 'sampling'],
    "Coding Agents & DevEx":        ['coding agent', 'code generat', 'developer product', 'developer experienc', 'vibe cod'],
}

# the sponsors most visitors know come first, then the ones who came back most often
KNOWN = ["google", "microsoft", "aws", "amazon", "ibm", "oracle", "red hat", "cisco", "datadog", "grafana labs", "elastic", "splunk",
         "gitlab", "github", "mongodb", "cloudflare", "dynatrace", "new relic", "pagerduty", "sentry", "harness", "cockroach labs",
         "clickhouse", "confluent", "hashicorp", "docker", "snyk", "atlassian", "jetbrains", "honeycomb", "teleport", "chainguard",
         "cribl", "coralogix", "incident.io", "rootly", "cast ai", "komodor"]


def _pattern(word):
    w = word if re.search(r"[.*]", word) else re.escape(word)
    return r"\b" + w + (r"s?\b" if len(word) <= 4 else "")   # "ai" is not in "maintain"


def topics(root, top=10, hot=3):
    """[(topic, is it one of the biggest)] over the live talks of every event."""
    rules = {t: re.compile("|".join(_pattern(w) for w in words), re.I) for t, words in TOPICS.items()}
    counts = dict.fromkeys(rules, 0)
    for path in glob.glob(os.path.join(root, "20*", "_db", "talks.csv")) + glob.glob(os.path.join(root, "past", "20*", "_db", "talks.csv")):
        with open(path, encoding="utf-8-sig", errors="replace") as f:
            for row in csv.DictReader(line.replace("\0", "") for line in f):
                if not _live(row.get("status")):
                    continue
                text = "%s %s" % (row.get("title") or "", row.get("abstract") or "")
                for t, rule in rules.items():
                    counts[t] += bool(rule.search(text))
    ranked = sorted((t for t in counts if counts[t]), key=lambda t: -counts[t])[:top]
    return [(t, i < hot) for i, t in enumerate(ranked)]


def audience(root):
    """The figures, or {} when there are none: the page then leaves the charts out."""
    try:
        with open(os.path.join(root, "_build", "attendee_stats.json"), encoding="utf-8") as f:
            a = json.load(f)
    except (OSError, ValueError):
        return {}
    if not (a.get("total_attendees_sampled") and a.get("role_breakdown") and a.get("seniority") and a.get("company_size")):
        return {}
    a["senior_pct"] = sum(s["pct"] for s in a["seniority"] if s["label"] != "Mid-Level")
    a["topics"] = topics(root)
    return a


_IN_A_SENTENCE = {"Software / Platform / DevOps": "software, platform and DevOps engineers",
                  "Executive / Founder / Leadership": "founders and engineering leaders",
                  "Business / Consulting / Product": "business, consulting and product", "ML / AI / Data": "ML/AI/data"}


def sentence(a):
    """The roles in words, for the FAQ."""
    parts = ["%d%% %s" % (s["pct"], _IN_A_SENTENCE.get(s["label"], s["label"])) for s in a.get("role_breakdown") or []]
    if len(parts) < 2:
        return ""
    return "Across our events, roughly %s, and %s. " % (", ".join([parts[0].replace("% ", "% are ", 1)] + parts[1:-1]), parts[-1])


# communities and media that stand among an event's sponsors, and second names of one company
NOT_SPONSORS = {"doug brazil", "gdg warsaw", "seattle systems", "rtfm", "dev.events"}
SAME = {"microsoft azure": "Microsoft", "incident": "incident.io"}


def known_first(sponsors):
    """Sponsors as they came (most editions first), each once, the widely known ones in front."""
    rank = {n: i for i, n in enumerate(KNOWN)}
    once = {}
    for s in sponsors:
        name = SAME.get(s["name"].strip().lower(), s["name"].strip())
        if name.lower() not in NOT_SPONSORS:
            once.setdefault(name.lower(), dict(s, name=name))
    return sorted(once.values(), key=lambda s: rank.get(s["name"].lower(), len(rank)))
