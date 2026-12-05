#!/bin/bash
set -euo pipefail
cat > app.log << 'EOF'
2026-04-01T00:00:01 INFO service started
2026-04-01T00:00:02 ERROR disk full
2026-04-01T00:00:03 WARN retry scheduled
2026-04-01T00:00:04 INFO error budget remaining
2026-04-01T00:00:05 ERROR port 8080 busy
2026-04-01T00:00:06 INFO ready
EOF
