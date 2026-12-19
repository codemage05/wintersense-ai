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
| 0:00–0:15 | Show Compare Delhi and the three scores. Keep AWS SAM local in view. | “I’m Riyaz. Imagine your cricket team usually practises at seven. In this Delhi replay, the air starts cleaner at 3:30. Why does WinterSense pick three for a 90-minute session?” |
| 0:15–0:37 | Show SAM Terminal 1 beside the app. Click Hyderabad once. Keep the new invocation and the HTTP 200 in the same take. | “Watch what happens when I select Hyderabad. React sends the plan through Vite to a local HTTP API. AWS SAM CLI runs the Python Lambda in Docker on my laptop. These eight characters match the start of the new request ID in the terminal.” |
| 0:37–0:52 | Return to the full planner. Show the dated Hyderabad replay, 11:30 and the 22.0% difference. | “Here, 11:30 scores 22% below seven. These are saved regional forecasts. The planner checks every overlapping hour and weights PM2.5 by time played.” |
| 0:52–1:11 | Click Compare Delhi. Show 54.7%, then the bars for 15:30 and 15:00. Hold on 53.50 versus 51.75. | “Back in Delhi, three scores 54.7% lower than seven on the exposure proxy. The two afternoon sessions share a full hour. Starting at three skips a dirtier half-hour at the end. That’s why it wins.” |
| 1:11–1:35 | Open Test forecast changes. Focus the slider at ±5 and press Right twice for ±5.5. Show all five starts and 44.30. | “What if three is already booked? Let each hour change by up to 5.5 micrograms per cubic metre. Shared hours change together. The order can flip. All five nearby starts still beat seven, including 3:30. This test assigns no probabilities.” |
| 1:35–2:05 | Close the dialog. Under Weather & air limits enter 34.5 for PM2.5. Click Find best window. Show 0 of 43. Change only Duration to 60 min and submit again. Show 15:30–16:30 and 1 of 45 below the chart. | “Here’s a planning limit of 34.5. It has no medical significance. The best session averages 34.5, but one hour reaches 34.9. Every hour must fit. All 43 starts fail. I’ll keep that limit and shorten practice to one hour. Now one of 45 starts fits, from 3:30 to 4:30.” |
| 2:05–2:29 | Open Forecast sources & decision details to show Deterministic, then scroll to the SAM bar and open Benchmark. Show the saved run time and the comparisons. | “The explanations follow fixed rules. A separate calculation agreed on all 96 replays, with 61 picks and 35 abstentions. Of those, 24 used an extreme limit. Against choosing the cleanest start, the planner won 20 times and tied 41.” |
| 2:29–2:40 | Close Benchmark, choose Compare Delhi again and hold on the three bars. | “These checks test scheduling. They can’t establish safety. For this captain, I’d move practice to the afternoon and stay flexible.” |

Use this narration only after the feature passes the [SAM verification](SAM.md#nearby-start-verification) on the recording laptop. If using the earlier release, show only the original pairs at ±5.5 and omit the five-start claim. Keep the same 34.5 demonstration. The Strict limit preset uses 1 and belongs to the separate stress test.

## Short writeup draft for a verified SAM recording

A college cricket captain has one ground and 90 minutes for winter practice. WinterSense AI compares full sessions using regional Open-Meteo weather and CAMS Global PM2.5 forecasts. It checks each overlapping hour against the captain’s limits and weights pollution by time played.

React calls a local HTTP API through Vite. AWS SAM CLI runs the packaged Python Lambda in Docker. The app displays the invocation ID from SAM. Planning and explanations are deterministic. This demo uses saved forecasts without cloud deployment or Bedrock inference.

In the Delhi replay, 15:00 scores 54.7% below 07:00 on the exposure proxy. Five nearby starts still beat 07:00 under a hypothetical ±5.5 µg/m³ change per hour, even as their order can change. At a planning ceiling of 34.5, shortening practice from 90 to 60 minutes yields one feasible start without relaxing the limit.

A second calculation agreed on 96 scheduling cases, including 35 abstentions. Compared with choosing the earliest minimum-PM2.5 start, the planner scored lower 20 times and tied 41 times. Forecast accuracy and health outcomes remain unmeasured.

I entered solo, chose the scheduling and local AWS approach, configured the runtime and tested the demo. OpenAI ChatGPT Work and Codex helped with research and review and generated substantial portions of the design, code, tests, interface and documentation.

## Submission checklist

- [ ] Confirm every recorded feature works from the revision you will publish. Keep the original event commit history and disclose any other AI tools used.
- [ ] Review tracked files and history for personal information, credentials and private account context before approving public release. Keep generated packages, logs, IAM files, the local launcher and environment files out of Git.
- [ ] After explicit approval, publish the reviewed repository and check access while signed out. Include the setup steps, limitations, measurement scope and data credits.
- [ ] After explicit approval, upload the recording to YouTube as public or unlisted. Confirm it plays signed out and is strictly under three minutes. Keep a few seconds of margin after export.
- [ ] After explicit approval, submit the public repository, video link and short writeup once via the event form. Save the confirmation. Internal target 20 December 2026 at 20:00 IST, before the Sunday midnight deadline. Registration, student verification and check-in have already been confirmed.

Prizes and interview selection are separate decisions. Neither is guaranteed.
