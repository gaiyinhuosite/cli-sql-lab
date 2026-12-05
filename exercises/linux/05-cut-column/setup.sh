#!/bin/bash
set -euo pipefail
cat > scores.csv << 'EOF'
name,score,city
ann,91,wuhan
bo,78,chengdu
chen,85,xian
EOF
