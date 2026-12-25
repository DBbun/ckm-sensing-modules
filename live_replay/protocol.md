# Replaying open glucose data as a live stream: rules written before the code (2026-12-24)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry; "module 5" is `cgm_gmi`.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

## Question
An internal review (AI reviewers) found: nothing in the entry receives data while it is being measured. If glucose readings come in one at a time, late, twice, out of order or not at all, does the glucose module (module 5) still give the right numbers, and does it say when its numbers are old or incomplete?

## Data
BIG IDEAs v1.1.3 (PhysioNet, open; 16 people, Dexcom G6, about 8 days each, 36,898 readings). Not CGMacros: its values were interpolated to one a minute, so its gaps are gone. Only aggregates leave the script.

## Known before writing this
From a look at the file structure: readings are 5 minutes apart; 27 gaps are longer than 7.5 minutes, 21 longer than 15 minutes, 8 longer than 3 hours; no time goes backwards or repeats; no reading is text ("Low", "High"); nobody has more than 9.9 days. **The files say when a reading was measured, not when it arrived.** So the real gaps are those left after the device filled in what it could, and every delay below is an assumption, not a measurement of a real phone.

## What is built
1. **A receiver:** a small web service on this computer only (127.0.0.1). It accepts one reading at a time as an HL7 FHIR R4 Observation (LOINC 99504-3, mg/dL), and keeps running totals per person. It returns the module 5 measures (mean, GMI, time in range, below and above range, CV, share of expected readings received), the age of the newest reading, and a status.
2. **A sender:** reads the files and sends each reading over HTTP in the order in which it would arrive.
3. **Rules of the receiver.** The same reading twice counts once. The same person and time with another value is refused. Refused too: another unit or code, no time, no value, a value outside 40 to 400 mg/dL (the sensor's range). Late and out-of-order readings count at the time they were measured.
4. **Status.** "Old" when the newest reading is more than 15 minutes old (three readings missed; DBbun's choice). "Too little data" until there are 14 days with 70% of the readings (Battelino et al., 2019). Nobody here has 14 days, so every summary must say so; that is part of the test. A result with too little data is sent on with the FHIR status "preliminary".

## Ways of arriving (assumptions; one fixed random seed)
| Name | Rule |
|---|---|
| On time | each reading arrives when measured |
| Phone away, filled in | once a day per person, at a random time, the phone is away for 30 to 180 minutes; all missed readings arrive together at the end (the G6 user guide says up to 3 hours can fill in; read in a third-party copy, ManualsLib) |
| Phone away, lost | the same absences; those readings never arrive |
| Maker's API | every reading arrives 1 hour late, the delay Dexcom states for its API in the United States (3 hours elsewhere) |
| Messy network | 5% of messages are sent twice; 5% arrive up to 30 minutes late, so out of order |
| Bad messages | one more message for every 100 is wrong: value 10 times too large, mmol/L, no time, another code, or a second value for the same time |

## What is measured
1. **Same answer?** After the last message, all measures for all 16 people equal module 5's own calculation on the whole file, to 1e-9. This must hold for every way except "lost". There, the difference is reported.
2. **Bad messages:** all refused, and no good one refused.
3. **Real gaps** in the files: share of expected readings present, number of gaps over 15 minutes, longest gap.
4. **How old is the newest reading?** At every 5 minutes of each person's record: share of the time it is over 15 minutes old, for each way of arriving.
5. **Low readings (under 70 mg/dL):** time from measurement to arrival, median and 95th percentile. This says whether such a stream could serve as an alarm.
6. **A view that hides the age:** when the newest reading is over 15 minutes old, how often is it off from the glucose measured at that moment by more than 20 mg/dL, or by more than 20% above 100 mg/dL? ("Phone away, filled in" and "Maker's API".)
7. **True speed:** 30 minutes of the 16 records, starting 24 hours in, sent at their original pace. Reported: time from the planned moment of sending until the value is in the receiver's answer, median and 95th percentile. The other runs keep the order and the original times but go as fast as the computer allows.

## Decision, set now
The entry may say that the glucose module runs on a live stream only if 1 and 2 hold for all 16 people. If not, the error and its repair are reported here. Whatever the result, no text may call this live data from a person, a test of a real phone or of Dexcom's service, or an alarm.

## Not done
No results by group: 16 people are too few (groups under 11 are suppressed). No use of the outside network. The FHIR example that is saved and validated comes from a SYNTHETIC person, not from these files.

---
**Added after the run, 2026-12-24.**
1. **The condition is met.** Same answer for 16 of 16 people in every way of arriving but "lost" (0 of 16, as expected; largest difference in a person: 0.02 points of GMI, 0.5 points of time in range). All 362 bad messages refused, no good one refused.
2. **Old value shown:** off by more than the limit in 17.1% (phone away) and 19.7% (one hour late) of the moments when the newest reading was old.
3. **Low readings (measure 5):** fewer than 11 people had one, so nothing is reported.
4. **True speed:** 90 readings from 15 people (one had a gap then); median 2.2 ms, 95th percentile 3.5 ms, longest 4.5 ms.
5. **Not in the rules, noted now:** a wrong value that comes before the right one would win; the bad messages here always came after it.
6. The first replay run on the real files is the one reported; nothing was changed after it.
