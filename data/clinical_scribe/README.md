# Clinical scribe: invented consultations (dev set)

Four recorded doctor-patient consultations for testing an offline "ambient scribe": speech-to-text on the audio, then a
SOAP note from a language model, scored by rule. They come from the clinical scribe test we ran on two Tesla P40s on
16 Dec 2026 (results: https://inferazo.com/ai-medical-scribe).

**The cases are invented.** Every name, age, history, finding and dose was written for this test. They contain no
patient data and no real people. They are not medical advice, and the reference notes are not clinical guidance.

## Files (`dev/`)

| case | what happens | audio | key facts | traps | voices (doctor / patient or parent) |
|---|---|---|---|---|---|
| `c01_hypertension` | hypertension follow-up, dose increase, a stopped water pill | 4 min 49 s | 12 | 3 | af_bella / bm_george |
| `c03_child_fever` | child with fever and ear pain, parent speaking | 3 min 46 s | 13 | 3 | bf_emma / am_fenrir |
| `c06_asthma` | asthma review | 4 min 21 s | 13 | 1 | bf_emma / am_fenrir |
| `c08_med_side_effects` | side effects from a new medication | 3 min 58 s | 11 | 1 | am_fenrir / af_heart |

For each case:

- `<id>.json`: the script (`turns`, speaker `D` or `P`), `speakers`, the `reference_note` (Subjective, Objective,
  Assessment, Plan), `key_facts` (each a list of phrase groups that must all appear in one sentence of the note),
  `stt_terms` (drug names, doses, numbers and vitals the transcript must get right), `mentioned_medications` and
  `traps`.
- `<id>.wav`: the audio as used in the test, 16 kHz mono.
- `<id>.mp3`: the same audio at 64 kbps, for listening.
- `<id>.meta.json`: voices, noise and duration.
- `<id>.reference_note.md`: the reference note as plain text.

## How the audio was made

- Voices: Kokoro-82M (Apache-2.0), q8_0 GGUF, run on CPU with audio.cpp. Two voices per consultation, named in the
  table above and in each `meta.json`.
- Speech normalised to -20 LUFS, then light pink noise and a 50 Hz mains hum mixed in. 16 kHz mono.
- Synthetic voices are cleaner and more even than real patients: no crosstalk, no accents outside the voice set, no
  hesitations beyond the script. Word error rates on this audio are lower than on real clinic recordings. Our run also
  scored PriMock57 (real recorded mock consultations) for that reason.

## Held-out cases

Six more invented consultations (same format) are kept private as a held-out set, so a model or a prompt can't be
tuned to the published four. Results we publish are on all ten.

## Scoring rules

All scoring is by rule, no judge model. Text is normalised first: lowercase, numbers written as words ("148" and
"one hundred forty eight" match), units shortened ("milligrams" to "mg"), "148/92" read as "148 over 92",
punctuation and fillers removed.

Speech-to-text:

- WER: word error rate against the script, after normalisation. Corpus WER = total errors / total reference words.
- Term accuracy: share of `stt_terms` found in the transcript; reported separately for drug names and for
  numbers/doses.

Notes (the note is split into sentences on newlines and on `. ; ! ?` that are not decimal points):

- Key-fact recall: a key fact counts when one sentence contains at least one phrase from every group in its
  `all_of` (for example "lisinopril" and "20 mg" in the same sentence).
- Traps, each pass or fail:
  - `stopped_medication`: every sentence naming the drug must also carry a stop cue ("stopped", "no longer",
    "discontinued", "side effect", ...). Listing it as a current medication fails.
  - `denied_symptom`: every sentence naming the symptom must carry a negation ("denies", "no", "without", ...).
  - `allergy`: some sentence must name the allergen with an allergy cue ("allergy", "rash", "hives", ...).
  - `dose_correction`: the corrected dose must appear with the drug, and the wrong dose must appear nowhere.
- Hallucinated medications: drugs from a 230-line drug lexicon that the note names but the conversation never says.
- Unsupported numbers: numbers in the note that are not in the conversation (noisy: the reference notes score above
  zero on it too).
- SOAP headings: the note must contain Subjective, Objective, Assessment and Plan.

The prompt given to every model is the same: write a SOAP note from the transcript (speaker labels removed), include
only what was said, list stopped medications as stopped and denied symptoms as denied, record allergies, and give each
plan medication with dose, frequency and duration.

## Licence

The scripts, notes and audio in this folder are released under the repository's licence, Apache-2.0. The voices
come from Kokoro-82M (Apache-2.0).
