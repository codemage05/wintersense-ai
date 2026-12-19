# Winter Hacks recording and submission

[Winter Hacks](https://www.wemakedevs.org/aws/winter) explicitly lists SAM CLI as a local AWS open-source option. The [event rules](https://www.wemakedevs.org/aws/winter/rules) require showing AWS in action in the video. Local projects qualify for evaluation. This plan makes no hosted deployment or model inference claim.

## Before recording

1. Use [SAM.md](SAM.md) in the checkout intended for publication. Run the benchmark once in Terminal 3 and check the saved time. The panel reads that run on demand. Do this before capturing the next click so the terminal is quiet.
2. Use browser full screen and increase the zoom until the labels read comfortably in a 720p preview. Capture only the app and a clean terminal window. Hide other tabs, account details, notifications and shell prompts containing personal paths.
3. Show Terminal 1's latest output. Click **Hyderabad** once while the browser and terminal are in view. Match the eight characters next to Lambda with the start of the newest SAM request ID. The planner request ID inside the evidence panel is a different identifier. When necessary, use the full **Lambda request** entry there.
4. If Terminal 1 lost its startup line, use the latest real invocation and show the SAM template or running Docker image. Show the actual SAM process or command in addition to its request log. Never reconstruct terminal evidence. Rehearse once before recording.

## Recording script · target 2 minutes 40 seconds

| Time | Show | Suggested narration |
| --- | --- | --- |
| 0:00–0:15 | Show Compare Delhi and the three scores. Keep AWS SAM local in view. | “One cricket ground. Ninety minutes. A captain would normally book seven in the morning. In this Delhi replay, even the cleanest starting hour misses the best session.” |
| 0:15–0:37 | Show Terminal 1 running SAM beside the app. Click Hyderabad once. Match the Lambda ID to the new invocation. | “Watch this click. React sends the practice plan through Vite to the local HTTP API. AWS SAM CLI runs the Python Lambda in Docker. The first eight characters of this request ID match the new terminal entry.” |
| 0:37–0:56 | Point to the dated Hyderabad replay, 11:30 and the highlighted interval. | “We use regional forecasts. The planner checks forty-three starts against the limits and weights each hour by minutes played. Starting at eleven thirty gives a predicted exposure proxy twenty-two percent below seven.” |
| 0:56–1:17 | Click Compare Delhi. Point to 114.30, 53.50 and 51.75 in order. | “Back in Delhi, seven scores a hundred and fourteen point three. The lowest starting PM two point five is at three thirty in the afternoon. Starting at three scores fifty-one point seven five instead of fifty-three point five.” |
| 1:17–1:42 | Open Test forecast changes. Focus the default ±5 slider and press Right twice for ±5.5. Point to both outcomes. | “Is that half-hour shift worth insisting on? Allow each hourly reading to move by five and a half micrograms per cubic metre. The shared hour cancels. The afternoon choices can swap places, while three still beats seven. This tests assumptions without assigning probabilities.” |
| 1:42–2:01 | Close the dialog. Click Strict limit. Point to 0 of 43 and open the forecast details. | “Here I set an intentionally extreme ceiling of one. All forty-three starts fail, so the planner declines to recommend a time. These are rule-based explanations. A regional forecast cannot certify a ground as safe.” |
| 2:01–2:29 | Return to the SAM bar. Open Benchmark. Show the run timestamp, 96 matches, 20 wins, 41 ties and local timing. | “A separate calculation matched all ninety-six replays. Sixty-one gave recommendations. Of thirty-five abstentions, twenty-four used that extreme limit. Against the lowest-start shortcut, full-session scoring won twenty times and tied forty-one. The timings cover repeated warm local requests. These checks measure scheduling correctness. Forecast accuracy remains untested.” |
| 2:29–2:40 | Close Benchmark. Select Compare Delhi and hold on the bars. | “For this captain, moving out of the morning is the stronger decision. The exact afternoon start can stay flexible.” |

Use figures visible in the recording. The slider starts at ±5 on a fresh comparison. For a second take, reselect Delhi or press Home followed by 22 right-arrow presses. Seven from zero reaches the tie at 1.75. Check the full Lambda request in the details panel if necessary. Record through the browser and real SAM terminal only. Keep the final cut strictly under three minutes.

## Short writeup draft for a verified SAM recording

WinterSense AI helps a college cricket captain with a booked ground choose a time during winter smog. It focuses on scheduling. Regional forecasts cannot compare nearby grounds or tell us when a local station last reported.

React calls a local HTTP API through Vite. AWS SAM CLI runs the packaged Python Lambda in Docker. The app checks every overlapping hour against the captain’s limits and minimises a time-weighted PM2.5 proxy. It can decline every start. A browser calculation shows which pairs of times could change order if hourly forecasts shifted. The replay uses Open-Meteo weather and CAMS Global air forecasts with deterministic explanations. There is no trained WinterSense forecaster, live Bedrock inference or cloud deployment.

A separate calculation matched all 96 scheduling cases on shared forecast inputs. Among 61 feasible cases, the planner scored lower than the earliest minimum-PM2.5 start in 20 and tied in 41. Of 35 abstentions, 24 tested a deliberately extreme ceiling. These checks establish neither forecast accuracy nor medical safety.

I entered solo. I chose the scheduling scope and local AWS approach, configured Docker and SAM, ran the replay benchmark and matched a browser request to the Lambda invocation log. OpenAI ChatGPT Work and Codex generated substantial portions of the design, implementation, tests, UI and documentation and assisted with research and review. The first 30 commits through `7ff76db` record Codex as both author and committer. The repository lists third-party sources, licences and data transformations.

## Submission checklist

- [ ] Confirm every recorded feature works from the revision you will publish. Keep the original event commit history and disclose any other AI tools used.
- [ ] Review tracked files and history for personal information, credentials and private account context before approving public release. Keep generated packages, logs, IAM files, the local launcher and environment files out of Git.
- [ ] After explicit approval, publish the reviewed repository and check access while signed out. Include the setup steps, limitations, measurement scope and data credits.
- [ ] After explicit approval, upload the recording to YouTube as public or unlisted. Confirm it plays signed out and is strictly under three minutes. Keep a few seconds of margin after export.
- [ ] After explicit approval, submit the public repository, video link and short writeup once via the event form. Save the confirmation. Internal target 20 December 2026 at 20:00 IST, before the Sunday midnight deadline. Registration, student verification and check-in have already been confirmed.

Prizes and interview selection are separate decisions. Neither is guaranteed.
