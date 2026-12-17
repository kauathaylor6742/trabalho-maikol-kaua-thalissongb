from collections import Counter


def resumo(timeline):
    return Counter(r["periodicidade"] for r in timeline)
