"""Print operational counts and fixed result codes, never content or article links."""
import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
for item in report["sources"]:
    print(item["source_id"], item["status"], item.get("collected", 0),
          item.get("reason", ""), ",".join(item.get("errors", [])))
print({k: v for k, v in report.items() if k not in {"sources", "candidates"}})
if not report["sources_collected"]:
    raise SystemExit("No articles collected")
