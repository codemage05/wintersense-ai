# WinterSense AI • 17 December 2026

New local Git project in ChatGPT Work. Confirmed the Winter Hacks rules and inspected real Hyderabad data from all three Open-Meteo services. Separate event check-in remains for Riyaz to confirm. Target submission on 20 December by 20:00 IST.

Decisions: Python 3.12, one local/Lambda JSON service, React + Vite, fixed Indian city catalogue, UTC hourly joins, IST scheduling. Keep Nova optional. No resources created, no AWS credentials here, verification pending. No app tests yet. Next implement ingestion and scoring.

Ingestion milestone • eight Indian cities geocoded and fetched successfully, 96 hourly timestamps per city. Saved actual forecast replays with separate receipt times. 11 provider tests passed. Next implement interval ranking.

Engine milestone • backend/engine.py ranks 15-minute starts using full-window overlap and reports three baselines where feasible. 35 tests passed. Next connect the service and local UI.

API milestone • backend/api.py serves local and Lambda requests, with cache.py and explain.py. 50 tests passed. A real Open-Meteo request wrote to DynamoDB Local 3.3.2 and a restarted Python server read the same record. No AWS cloud calls or Nova inference. Next verify the React planner.
