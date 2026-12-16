import json
cfg = json.load(open("config.json"))
print(f"Serving on port {cfg['server']['port']} with {cfg['workers']} workers")
