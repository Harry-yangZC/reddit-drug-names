"""
slang_mapping.py

Module that builds a mapping from slang term → drug category,
based on the DEA "Drug Slang Code Words" list.
"""
import re
from typing import Dict, List

# ----------------------------------------------------------------------------
# 1) Raw slang-code block as a single multiline string
# ----------------------------------------------------------------------------
# 1. If select 'Marijuana Concentrates'
# raw_terms = """
# Marijuana Concentrates:
# 246; BHO; Badder; Budder; Butter; Dabs; 
# Ear Wax; Err; Honey Oil; SAP; Shatter; Wax 
# """

# 2. If select 'Fentanyl and Fentanyl Derivatives'
raw_terms = """
Fentanyl and Fentanyl Derivatives:
Apache; Birria (mixed with heroin); Butter; China Girl; 
China Town; China White; Chinese; Chinese Food; Crazy; 
Crazy One; Dance Fever; Dragon; Dragon's Breath; 
Facebook (mixed with heroin in pill form); Fent; Fenty; Fire; 
Friend; Girl; Goodfella; Great Bear; He-Man; Jackpot; King Ivory; Lollipop; 
Murder 8; Poison; Shoes; Tango & Cash; Toe Tag Dope; White Girl
"""

# ----------------------------------------------------------------------------
# 2) Build the mapping on import
# ----------------------------------------------------------------------------
slang_to_category: Dict[str, List[str]] = {}
current_cat = None
for line in raw_terms.splitlines():
    line = line.strip()
    if not line:
        continue
    # Category header ends with ':'
    if line.endswith(':'):
        current_cat = line[:-1].strip()
        continue
    # If no category header, skip
    if current_cat is None:
        continue
    # Otherwise parse terms separated by ';'
    for term in line.split(';'):
        term = term.strip()
        if not term:
            continue
        key = term.lower()
        slang_to_category.setdefault(key, []).append(current_cat)

# Explicit export
__all__ = ['slang_to_category']

# ----------------------------------------------------------------------------
# 3) Quick CLI for manual inspection
# ----------------------------------------------------------------------------
if __name__ == '__main__':
    print(f"Built mapping with {len(slang_to_category)} slang terms across categories:")
    for key, cats in sorted(slang_to_category.items()):
        cats_str = ", ".join(cats)
        print(f"  {key!r}: {cats_str}")
