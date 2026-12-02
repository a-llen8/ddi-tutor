"""A 20-question exam: balanced severity, no repeated pair, a score per level.
No Streamlit code here, so everything can be tested on its own."""

EXAM_LENGTH = 20
LEVELS = ("Major", "Moderate", "Minor")


def draw_exam(pairs, rng, n=EXAM_LENGTH):
    """List of (drug_a, drug_b, severity). pairs is a table of graded pairs
    (columns drug_a, drug_b, severity). Levels get equal shares (7, 7 and 6 for
    20 questions, the level with 6 chosen at random), no pair repeats, and the
    order is shuffled. Unknown is never asked."""
    sev = pairs["severity"]
    levels = [s for s in LEVELS if (sev == s).any()]
    if not levels:
        raise ValueError("no graded pairs")
    pools = {lv: pairs[sev == lv] for lv in levels}
    base, extra = divmod(n, len(levels))
    bonus = {int(i) for i in rng.permutation(len(levels))[:extra]}
    quota = {lv: base + (1 if i in bonus else 0) for i, lv in enumerate(levels)}

    take = {lv: min(quota[lv], len(pools[lv])) for lv in levels}
    short = sum(quota[lv] - take[lv] for lv in levels)
    while short:
        room = [lv for lv in levels if take[lv] < len(pools[lv])]
        if not room:
            break
        take[room[0]] += 1
        short -= 1

    out = []
    for lv in levels:
        pool = pools[lv]
        for i in rng.choice(len(pool), size=take[lv], replace=False):
            row = pool.iloc[int(i)]
            out.append((row["drug_a"], row["drug_b"], row["severity"]))
    return [out[int(i)] for i in rng.permutation(len(out))]


def score_exam(questions, guesses):
    """Score the questions that have a guess. Returns right, total, by_level
    ({level: (right, asked)}) and wrong ([(a, b, truth, guess)])."""
    counts = {lv: [0, 0] for lv in LEVELS}
    wrong = []
    for (a, b, truth), guess in zip(questions, guesses):
        counts[truth][1] += 1
        if guess == truth:
            counts[truth][0] += 1
        else:
            wrong.append((a, b, truth, guess))
    return {"right": sum(r for r, _ in counts.values()),
            "total": min(len(questions), len(guesses)),
            "by_level": {lv: (r, t) for lv, (r, t) in counts.items() if t},
            "wrong": wrong}


def format_time(seconds):
    """Minutes and seconds, for example 7:05."""
    s = max(0, int(round(seconds)))
    return f"{s // 60}:{s % 60:02d}"