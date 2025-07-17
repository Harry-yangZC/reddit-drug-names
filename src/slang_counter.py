"""
slang_counter.py

Count occurrences of slang terms in Reddit Pushshift dumps (comments & submissions).
Produces full category frequencies and filtered slang-term lists.
"""
import argparse
import re
from pathlib import Path
from collections import defaultdict, Counter
from typing import Dict, List

from src.stream_utils import stream_zst_json
from src.slang_mapping import slang_to_category

# ----------------------------------------------------------------------------
# Helpers: preprocess mapping into single- and multi-word dicts
# ----------------------------------------------------------------------------
def preprocess_slang(slang_map: Dict[str, List[str]]):
    single, multi = {}, {}
    for term, cats in slang_map.items():
        # strip parentheticals, normalize
        base = re.sub(r"\s*\([^)]*\)", '', term).lower()
        norm = re.sub(r'[^0-9a-z]+', ' ', base).strip()
        if ' ' in norm:
            multi[norm] = cats
        else:
            single[norm] = cats
    return single, multi


slang_single, slang_multi = preprocess_slang(slang_to_category)

# ----------------------------------------------------------------------------
# Build a trie for multi-word slang
# ----------------------------------------------------------------------------
def build_phrase_trie(phrases: Dict[str, List[str]]):
    root = {}
    for phrase, cats in phrases.items():
        node = root
        for w in phrase.split():
            node = node.setdefault(w, {})
        node['_end'], node['_cats'] = True, cats
    return root


phrase_trie = build_phrase_trie(slang_multi)

# ----------------------------------------------------------------------------
# Tokenizer / normalizer
# ----------------------------------------------------------------------------
def tokenize_and_normalize(text: str) -> List[str]:
    cleaned = re.sub(r'[^0-9a-z]+', ' ', text.lower())
    return cleaned.strip().split()

# ----------------------------------------------------------------------------
# Counting logic for a single text
# ----------------------------------------------------------------------------
def count_slang_in_text(text: str,
                         cat_counter: Counter,
                         term_counter: Dict[str, Counter]):
    tokens = tokenize_and_normalize(text)
    i = 0
    n = len(tokens)
    while i < n:
        w = tokens[i]
        # Multi-word match using trie
        if w in phrase_trie:
            node, j = phrase_trie[w], i + 1
            last_cats, match_len = None, 0
            while j < n and tokens[j] in node:
                node = node[tokens[j]]
                j += 1
                if '_end' in node:
                    last_cats, match_len = node['_cats'], j - i
            if last_cats:
                phrase = ' '.join(tokens[i:i+match_len])
                for cat in last_cats:
                    cat_counter[cat] += 1
                    term_counter[cat][phrase] += 1
                i += match_len
                continue
        # Single-word + simple plural handling
        base = w
        if base not in slang_single:
            if base.endswith('ies'):
                base = base[:-3] + 'y'
            elif base.endswith('s'):
                base = base[:-1]
        if base in slang_single:
            for cat in slang_single[base]:
                cat_counter[cat] += 1
                term_counter[cat][base] += 1
        i += 1

# ----------------------------------------------------------------------------
# Process one .zst file
# ----------------------------------------------------------------------------
def process_zst_file(path: Path,
                     is_submission: bool,
                     cat_counter: Counter,
                     term_counter: Dict[str, Counter]):
    for rec in stream_zst_json(str(path)):
        if is_submission:
            title = rec.get('title', '') or ''
            selftext = rec.get('selftext', '') or ''
            if selftext.lower() in ('[deleted]', '[removed]'):
                selftext = ''
            text = f"{title} {selftext}".strip()
        else:
            text = rec.get('body', '') or ''
        if text:
            count_slang_in_text(text, cat_counter, term_counter)

# ----------------------------------------------------------------------------
# Normalize raw term for lookup
# ----------------------------------------------------------------------------
def normalize_for_lookup(raw: str) -> str:
    base = re.sub(r"\s*\([^)]*\)", '', raw).lower()
    return re.sub(r'[^0-9a-z]+', ' ', base).strip()

# ----------------------------------------------------------------------------
# Main workflow
# ----------------------------------------------------------------------------
def main(raw_dir: Path, threshold: int) -> List[str]:
    comments_path = raw_dir / 'Drugs_comments.zst'
    subs_path     = raw_dir / 'Drugs_submissions.zst'

    cat_counter = Counter()
    term_counter = defaultdict(Counter)

    # Count in both dumps
    process_zst_file(comments_path, False, cat_counter, term_counter)
    process_zst_file(subs_path,     True,  cat_counter, term_counter)

    # Build category->raw terms map
    cat_to_raw = defaultdict(list)
    for rt, cats in slang_to_category.items():
        for cat in cats:
            cat_to_raw[cat].append(rt)

    # 1) FULL counts
    print("\n--- Full Category Frequencies (all terms) ---")
    # compute total per category
    full_totals = {
        cat: sum(term_counter[cat].get(normalize_for_lookup(rt), 0)
                 for rt in raw_terms)
        for cat, raw_terms in cat_to_raw.items()
    }
    # iterate categories in descending order
    for cat, total in sorted(full_totals.items(), key=lambda x: x[1], reverse=True):
        raw_terms = cat_to_raw[cat]
        print(f"{cat}: {total}")
        # compute and sort individual terms
        term_counts = [
            (rt, term_counter[cat].get(normalize_for_lookup(rt), 0))
            for rt in raw_terms
        ]
        term_counts.sort(key=lambda x: x[1], reverse=True)
        for rt, cnt in term_counts:
            print(f"    {rt}: {cnt}")
        print()

    # 2) FILTERED counts
    print(f"--- Filtered (freq ≥ {threshold}) ---")
    filtered = []
    for cat, raw_terms in cat_to_raw.items():
        kept = [ (rt, term_counter[cat].get(normalize_for_lookup(rt),0))
                 for rt in raw_terms
                 if term_counter[cat].get(normalize_for_lookup(rt),0) >= threshold ]
        if not kept:
            continue
        total = sum(cnt for _, cnt in kept)
        print(f"{cat}: {total}")
        for rt, cnt in sorted(kept, key=lambda x: x[1], reverse=True):
            print(f"    {rt}: {cnt}")
        print()
        filtered.extend([rt for rt,_ in kept])

    filtered = sorted(set(filtered))
    print(f"Filtered slang terms (≥{threshold} occurrences): {filtered}")
    return filtered

# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Count slang usage in .zst dumps')
    parser.add_argument('--raw-dir', type=str,
                        default=str(Path(__file__).resolve().parent.parent / 'data' / 'raw'),
                        help='Directory containing Drugs_comments.zst & Drugs_submissions.zst')
    parser.add_argument('--threshold', type=int, default=100,
                        help='Minimum count to include in filtered output')
    args = parser.parse_args()
    filtered_terms = main(Path(args.raw_dir), args.threshold)
    # Save filtered terms to file
    with open('filtered_terms.txt','w') as f:
        f.write("\n".join(filtered_terms))

# Run: python src/slang_counter.py --raw-dir ./data/raw --threshold 100
