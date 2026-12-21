#!/bin/bash
# Summary tables in results/v5/summary-*.md, then the four figures of the post in blogpost/assets/.
set -e
cd "$(dirname "$0")/../src"
python3 analyze_v5.py natural A
python3 analyze_v5.py natural B1
python3 analyze_v5.py natural B2
python3 make_post_figures_v5.py
