# Winter Hacks handoff

[Event](https://www.wemakedevs.org/aws/winter) · [Rules](https://www.wemakedevs.org/aws/winter/rules)

Registration, student verification and event check-in have been confirmed by Riyaz. Preserve the genuine commit history. One solo submission through the event form. Internal deadline Sunday 20 December 2026 at 20:00 IST, four hours before the announced midnight close.

## Draft writeup

WinterSense AI helps college sports coordinators choose when to practise outdoors during winter. It ranks complete sessions using regional PM2.5 forecasts, wind, precipitation and the organiser's schedule. It shows why a preferred time differs and abstains when constraints or missing data prevent a defensible choice.

The current prototype uses Open-Meteo with CAMS Global and GeoNames. We tested forecast caching with Amazon DynamoDB Local and packaged a Python Lambda handler for API Gateway. In 96 scheduling checks, all 61 choices and 35 abstentions agreed with a separate reference calculation. These are forecast comparisons. They do not demonstrate improved health outcomes.

OpenAI ChatGPT Work / Codex assisted with planning, coding, testing, design and documentation. See README and the data credits for dependencies, licences and transformations. Update this paragraph to name any additional tools actually used, and state the exact AWS deployment and explanation mode shown in the recording.

## Recording plan • aim for 2 minutes 50 seconds

- 0:00–0:15 • Show the planner. A captain has a ground from 06:00 to 18:00 and wants 90 minutes of practice. How should they compare a whole session?
- 0:15–0:50 • Show the labelled Hyderabad forecast replay. Select 07:00 as preferred. Read 11:30–13:00 and the alternatives. The predicted exposure proxy is 22.0% lower than at 07:00. Show what the graph represents.
- 0:50–1:15 • Open the evidence panel. Compare 66.55 with 51.90 µg·h/m³. Explain overlap and the regional resolution. Avoid safety claims.
- 1:15–1:35 • Set the PM2.5 ceiling to 1 as an intentionally strict test. Show abstention, then reset.
- 1:35–2:15 • Show a real live request, the AWS service actually used and a repeated request that hits the cache. If still local, show the labelled package rehearsal on port 8789. Only call it DynamoDB Local if the evidence panel reports that store. If the provider is unavailable, use the dated replay and explain the limitation. Never show credentials or account identifiers. Show the active explanation provider.
- 2:15–2:40 • Show evaluation results. Explain how 20 of 61 comparisons beat a start-only heuristic, with the rest tied.
- 2:40–2:50 • Close on the decision and limitation. The captain can compare full practice windows and see when data is insufficient.

## Before submitting

- [ ] Demonstrate functioning AWS technology on screen. Verify the current event rules again if relying only on a local developer tool.
- [ ] Review code, attribution, AI disclosure and ownership. Obtain approval before publication.
- [ ] Publish a public repository with history and check access signed out.
- [ ] Finalise the problem, build and AWS writeup using only working features.
- [ ] Upload a public or unlisted YouTube video strictly under three minutes. Check it signed out.
- [ ] Confirm the official submission form, enter the actual links once and save the receipt. No live judging call.
