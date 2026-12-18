# Winter Hacks recording and submission

[Winter Hacks](https://www.wemakedevs.org/aws/winter) explicitly lists SAM CLI as a local AWS open-source option. The [event rules](https://www.wemakedevs.org/aws/winter/rules) require showing AWS in action in the video. Local projects qualify for evaluation. This plan makes no hosted deployment or model inference claim.

## Before recording

1. Follow [SAM.md](SAM.md). Run `bash sam.sh start` in Terminal 1. Confirm three Docker invocations pass and the HTTP routes mount. Run `bash sam.sh ui` in Terminal 2 and open the planner. Do this before recording to cache the image.
2. Use a third terminal for `bash sam.sh benchmark`. Keep its result visible. Wait for it to finish. Select Hyderabad in React so the latest request appears in the SAM logs.
3. Frame the planner and Terminal 1 with readable text, close other tabs and hide notifications. Check that the short Lambda ID in the bar matches the corresponding full request ID in Terminal 1. Do not show account identifiers, AWS credentials or personal files.
4. Rehearse with actual local Docker output. A host test, a static screenshot and the Python rehearsal on 8789 cannot stand in for that evidence.

## Recording script · target 2 minutes 40 seconds

| Time | Show | Suggested narration |
| --- | --- | --- |
| 0:00–0:17 | Hyderabad practice form, 07:00 preference, 90 minutes | “Our cricket captain has one ground from six to six. A single air-quality reading misses what happens during a whole practice. When should the team start, and when should we decline to recommend?” |
| 0:17–0:42 | Terminal 1, `sam local start-api` and mounted routes, then click Hyderabad in React | “This is AWS SAM CLI running our Python Lambda locally in Docker. React calls an HTTP API v2 route. Watch this invocation appear in SAM and match the request ID on the planner.” |
| 0:42–1:02 | Dated forecast label, result and proxy comparison | “These are saved regional forecasts. We check 43 possible starts, weight PM2.5 by the minutes spent in each forecast interval and enforce wind and rain limits. At 11:30 the proxy is 22 percent lower than at seven.” |
| 1:02–1:35 | Click Compare Delhi, pause on the three horizontal bars | “The obvious shortcut is to start when the air looks best. In Delhi that's 15:30. But over 90 minutes that scores 53.50. Starting at 15:00 scores 51.75. That is also 54.7 percent below our preferred morning practice.” |
| 1:35–1:56 | Click Strict limit. Show ceiling, 0 of 43 and no recommendation | “Here I deliberately set a very strict test limit. Every start exceeds it. The app explains why it abstains and suggests moving indoors or postponing. A lower forecast proxy cannot certify safety.” |
| 1:56–2:15 | Expand forecast sources, decision details and request ID | “We expose retrieval times, resolution, exclusion counts and the active explanation provider. This run uses a deterministic explanation. Forecast data can be incomplete or stale.” |
| 2:15–2:40 | Terminal 3 benchmark, then return to the decision | “I compared eight cities, three dates and four settings against a separate quarter-hour calculation. All 61 recommendations and 35 abstentions agreed. This checks scheduling correctness. A captain can see when a change matters, and why.” |

Only narrate a SAM benchmark result after it passes on the recorded laptop. Otherwise label the saved evaluation as the earlier Python replay benchmark. Avoid claiming prediction accuracy, medical benefit, live AI, sensor-level precision or cloud performance.

## Short writeup draft for a verified SAM recording

WinterSense AI helps a college sports captain decide when to practise during winter smog. It scores complete sessions against regional Open-Meteo and CAMS forecasts, checks each overlapping hour against weather and air limits and shows why a different start may work better. When no window qualifies, it explains the exclusions.

The React planner calls an HTTP API emulated by AWS SAM CLI. SAM runs the Python Lambda locally in Docker using our packaged backend. We can trace a click to its Lambda request and replay a recorded forecast even without live provider access. The demo uses deterministic explanations. Separate testing also exercised forecast caching with Amazon DynamoDB Local.

A reference implementation agreed on all 96 replay cases. The full-session choice reduced the predicted concentration-time proxy against the lowest-starting-PM2.5 heuristic in 20 of 61 feasible cases and tied in the rest. These are scheduling comparisons on saved forecasts.

OpenAI ChatGPT Work / Codex assisted with implementation, design, testing, research and documentation. See the README and data notes for third-party credits, licences and transformations.

## Submission checklist

- [ ] Confirm every recorded feature works from the revision you will publish. Keep the original event commit history and disclose any other AI tools used.
- [ ] Review tracked files and history for personal information, credentials and private account context before approving public release. Keep generated packages, logs, IAM files, the local launcher and environment files out of Git.
- [ ] Publish the approved repository and check access while signed out. Include the setup steps, limitations, measurement scope and data credits.
- [ ] Upload the recording to YouTube as public or unlisted. Confirm it plays signed out and is strictly under three minutes. Keep a few seconds of margin after export.
- [ ] Submit the public repository, video link and short writeup once via the event form. Save the confirmation. Internal target 20 December 2026 at 20:00 IST, before the Sunday midnight deadline. Registration, student verification and check-in have already been confirmed.

Prizes and interview selection are separate decisions. Neither is guaranteed.
