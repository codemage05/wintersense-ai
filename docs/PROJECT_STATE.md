# WinterSense AI • 17 December 2026

New local Git project in ChatGPT Work. Confirmed the Winter Hacks rules and inspected real Hyderabad data from all three Open-Meteo services. Separate event check-in remains for Riyaz to confirm. Target submission on 20 December by 20:00 IST.

Decisions: Python 3.12, one local/Lambda JSON service, React + Vite, fixed Indian city catalogue, UTC hourly joins, IST scheduling. Keep Nova optional. No resources created, no AWS credentials here, verification pending. No app tests yet. Next implement ingestion and scoring.

Ingestion milestone • eight Indian cities geocoded and fetched successfully, 96 hourly timestamps per city. Saved actual forecast replays with separate receipt times. 11 provider tests passed. Next implement interval ranking.

Engine milestone • backend/engine.py ranks 15-minute starts using full-window overlap and reports three baselines where feasible. 35 tests passed. Next connect the service and local UI.

API milestone • backend/api.py serves local and Lambda requests, with cache.py and explain.py. 50 tests passed. A real Open-Meteo request wrote to DynamoDB Local 3.3.2 and a restarted Python server read the same record. No AWS cloud calls or Nova inference. Next verify the React planner.

UI milestone • React/Vite production build passed. Chromium verified the saved Hyderabad scenario, PM ceiling abstention, reset, help and live request. Reviewed layouts at 1360 and 390 pixels. Next cross-check schedules against an independent implementation.

Evaluation milestone • 96 replay scenarios matched independent quarter-hour enumeration. 288 local HTTP requests. See evaluation/results.json. Next prepare the AWS deployment review.

AWS milestone • infrastructure/template.yaml passed cfn-lint in us-east-1. Built the Linux Lambda package locally and verified the replay response in isolation. See docs/AWS.md for estimates, role boundaries and cleanup. No upload, provisioned resources or permission changes.
