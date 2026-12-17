import json
import sys

from .main import detail

print(json.dumps(detail(sys.argv[1] if len(sys.argv) > 1 else "GOV-301"), indent=2))
