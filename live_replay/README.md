# Live replay: recorded glucose readings sent as a stream (prototype v0.1)

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Code written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

Recorded readings from 16 people are sent one at a time, over HTTP on one computer, to a small receiver that keeps the measures of module 5 (`cgm_gmi`) (GMI, time in range and the rest) up to date. Rules and decision, written before the code: `protocol.md`.

**What it is not:** live data from a person, a test of a real phone or of Dexcom's service, or an alarm. The files say when each reading was measured, not when it arrived, so **every delay, absence and wrong message here is simulated**.

## Files
| File | Role |
|---|---|
| `receiver.py` | The web service: takes one reading as an HL7 FHIR R4 Observation, checks it, keeps running totals, answers with the measures, the age of the newest reading and a status; also gives GMI and time in range as FHIR |
| `replay.py` | Sends the readings in the order of arrival, compares the end result with module 5's own calculation, measures the delays |
| `results/replay.json` | All ways of arriving; aggregates only |
| `results/true_speed.json` | 30 minutes at the original pace |
| `results/SYNTHETIC_example_bundle.json`, `fhir_validation.txt` | What goes in and what comes out, for a synthetic person; official HL7 validator: 0 errors, 0 warnings |

## Run
```
python -I live_replay/replay.py test
python -I live_replay/replay.py run  <data_dir>/big_ideas_1.1.3
python -I live_replay/replay.py pace <data_dir>/big_ideas_1.1.3 30
```

## Result (2026-12-24, BIG IDEAs, 36,898 Dexcom G6 readings)
| Way of arriving (simulated) | People whose end result equals module 5's | Time with no reading in the last 15 minutes |
|---|---|---|
| On time | 16 of 16 | 3.1% (gaps in the files) |
| Phone away 30 to 180 minutes a day, filled in later | 16 of 16 | 9.3% |
| The same, readings lost | 0 of 16, as expected | 9.4% |
| Maker's API, one hour late | 16 of 16 | 100% |
| 5% sent twice, 5% up to 30 minutes late | 16 of 16 | 3.1% |
| 1 wrong message for every 100 | 16 of 16 | 3.1% |

- **The condition is met:** same results for everyone in every way but "lost", all 362 wrong messages refused, no good one refused.
- **Readings lost for good** changed the results little here: at most 0.02 points of GMI and 0.5 points of time in range in any person. The absences were random; people whose phone is away when their glucose is high would be affected more.
- **An old value is not today's value.** When the newest reading was over 15 minutes old, it was off from the glucose measured at that moment by more than 20 mg/dL (more than 20% above 100 mg/dL) 17% of the time with the phone away and 20% of the time with a one-hour delay. So the receiver always gives the age.
- **Too little data.** Nobody has 14 days, so every result is marked "too little data" and sent on as FHIR "preliminary".
- **Real gaps:** 21 over 15 minutes, the longest 21.9 hours; the median person has 98.8% of the expected readings, the lowest 75.3%. These are the gaps left after the device filled in what it could.
- **Low readings:** fewer than 11 people had one, so their delay is not reported.
- **True speed:** 30 minutes at the original pace, 90 readings from 15 people (the sixteenth had a gap then). From the planned moment of sending to the receiver's answer: median 2.2 thousandths of a second, longest 4.5. This is the receiver's own delay on one computer, not a phone's or a network's.

## Known limits
- The first value received for a time wins. If the wrong one comes first, the right one is refused.
- Readings in mmol/L are refused, not converted.
- No sign-in, no encryption, data in memory only: it listens on 127.0.0.1 and must not be opened to a network as it is.
- 16 people, so no results by group.
- Only glucose. Steps and cuff readings of the reference application still come from files.
