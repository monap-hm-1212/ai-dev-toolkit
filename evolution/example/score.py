import json
from pathlib import Path

request = json.loads(Path("request.json").read_text())
print(json.dumps({"score": int(request["observation"]["answer"] == request["expected"])}))
