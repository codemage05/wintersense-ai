# Winter Hacks recording and submission

[Winter Hacks](https://www.wemakedevs.org/aws/winter) explicitly lists SAM CLI as a local AWS open-source option. The [event rules](https://www.wemakedevs.org/aws/winter/rules) require showing AWS in action in the video. Local projects qualify for evaluation. This plan makes no hosted deployment or model inference claim.

## Before recording

1. If the two working terminals are still running, leave them open. Otherwise use [SAM.md](SAM.md) to start the API and UI. The benchmark panel reads the saved file on demand. It needs a new run only if the report is missing, outdated for your code or invalid.
2. Use browser full screen and increase the zoom until the labels read comfortably in a 720p preview. Capture only the app and a clean terminal window. Hide other tabs, account details, notifications and shell prompts containing personal paths.
3. Show Terminal 1's latest output. Click **Hyderabad** once while the browser and terminal are in view. Match the eight characters next to Lambda with the start of the newest SAM request ID. The planner request ID inside the evidence panel is a different identifier. When necessary, use the full **Lambda request** entry there.
4. If Terminal 1 lost its startup line, use the latest real invocation and show the SAM template or running Docker image. Never reconstruct terminal evidence. Rehearse once before recording.

## Recording script · target 2 minutes 40 seconds

| Time | Show | Suggested narration |
| --- | --- | --- |
| 0:00–0:15 | Hyderabad, 90 minutes, 07:00 preferred | “Our college cricket team usually practises at seven. On a winter smog day, the air can change while we play. Which ninety minutes should we book?” |
| 0:15–0:37 | Show the running SAM API beside the planner. Click Hyderabad and point to the matching request ID. | “Here’s a real request. React calls the HTTP API that AWS SAM CLI runs locally. Docker runs our Python Lambda. These first eight characters match the request in the terminal.” |
| 0:37–0:56 | Maximise the browser. Point to the replay label, time and chart. | “We’re replaying saved regional forecasts. The planner checks forty-three starts, rejects windows that fail any limit and weights each hour by the minutes we play in it. At eleven thirty the exposure proxy is twenty-two percent lower than at seven.” |
| 0:56–1:17 | Click Compare Delhi. Point to all three bars. | “Delhi shows why duration matters. The lowest starting concentration is at three thirty. But across the whole session, three o’clock scores fifty-one point seven five, beating fifty-three point five. Both beat the morning practice by a wide margin.” |
| 1:17–1:42 | Open Test forecast changes. Start at zero, then select ±5.5. | “Should the captain really move practice by half an hour? Suppose each forecast hour can shift by five and a half. These two sessions share an hour, so that part cancels. Their order can reverse, while the advantage over the morning holds. This is a stress test.” |
| 1:42–2:01 | Close the panel. Click Strict limit. Show zero feasible starts and decision details. | “When I set an intentionally strict limit, all forty-three starts fail. WinterSense suggests postponing or moving indoors. The explanation comes from our rules. We show the source and resolution, because these forecasts cannot certify safety.” |
| 2:01–2:29 | Open Benchmark. Show the timestamp, 96 matches, baseline bars and latency. | “I checked eight cities, three dates and four settings against a separate calculation. All sixty-one recommendations and thirty-five abstentions matched. Full-session scoring beat the lowest-start shortcut twenty times and tied otherwise. These are warm local measurements. The benchmark tests the scheduler, and forecast accuracy is still an open question.” |
| 2:29–2:40 | Return to the Delhi decision and end on the comparison. | “For the captain, moving out of the morning makes a clear difference in this replay. The exact afternoon slot is a closer call.” |

Use the actual figures visible in the recording. In the Delhi dialog, the slider moves by 0.25 per arrow-key step. From zero, 7 right-arrow presses give the tie at 1.75 and 22 give 5.5. Keep the output below three minutes after editing.

## Short writeup draft for a verified SAM recording

WinterSense AI helps a college sports captain decide when to practise during winter smog. It scores complete sessions against regional Open-Meteo and CAMS forecasts, checks each overlapping hour against weather and air limits and shows why a different start may work better. When no window qualifies, it explains the exclusions.

The React planner calls an HTTP API emulated by AWS SAM CLI. SAM runs the Python Lambda locally in Docker using our packaged backend. We can trace a click to its Lambda request and replay a recorded forecast even without live provider access. An interactive what-if test exposes which comparisons can reverse under hypothetical hourly PM2.5 changes. The demo uses deterministic explanations. Separate testing also exercised forecast caching with Amazon DynamoDB Local.

A reference implementation agreed on all 96 replay cases. The full-session choice reduced the predicted concentration-time proxy against the lowest-starting-PM2.5 heuristic in 20 of 61 feasible cases and tied in the rest. These are scheduling comparisons on saved forecasts.

OpenAI ChatGPT Work / Codex assisted with implementation, design, testing, research and documentation. See the README and data notes for third-party credits, licences and transformations.

## Submission checklist

- [ ] Confirm every recorded feature works from the revision you will publish. Keep the original event commit history and disclose any other AI tools used.
- [ ] Review tracked files and history for personal information, credentials and private account context before approving public release. Keep generated packages, logs, IAM files, the local launcher and environment files out of Git.
- [ ] Publish the approved repository and check access while signed out. Include the setup steps, limitations, measurement scope and data credits.
- [ ] Upload the recording to YouTube as public or unlisted. Confirm it plays signed out and is strictly under three minutes. Keep a few seconds of margin after export.
- [ ] Submit the public repository, video link and short writeup once via the event form. Save the confirmation. Internal target 20 December 2026 at 20:00 IST, before the Sunday midnight deadline. Registration, student verification and check-in have already been confirmed.

Prizes and interview selection are separate decisions. Neither is guaranteed.
