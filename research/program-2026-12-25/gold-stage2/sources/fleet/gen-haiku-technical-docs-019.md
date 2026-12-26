Model: claude-haiku-5-5
Genre: technical-docs
Topic: pairing a foot pedal with a dictation app for physiotherapy notes
Prompt: Write a technical documentation section about pairing a foot pedal with a dictation app for physiotherapy notes (120-350 words)

## Pairing a Foot Pedal with a Dictation App

This section describes how to connect a foot pedal to a dictation app so clinicians can dictate physiotherapy notes hands-free during or after treatment.

**Requirements**

- A USB or Bluetooth foot pedal that presents itself as a keyboard (HID) device, or one with a vendor driver that emits keystrokes.
- A dictation app with a configurable push-to-talk hotkey.
- A key remapper for the operating system, if the pedal's output needs to change (for example, AutoHotkey on Windows, Karabiner-Elements on macOS, or xremap on Linux).

**Setup**

1. Connect the pedal and confirm that the operating system lists it as an input device.
2. Press each pedal switch and note the keystroke it sends. Most pedals send a single key, such as F13 or a function key.
3. In the dictation app, set push-to-talk to the same key. Clear any default hotkey that conflicts with it.
4. If the app needs press-and-hold behavior, configure the remapper to send key-down on press and key-up on release.
5. Test in a plain text field, not in a patient record. Confirm that recording starts on press, stops on release, and that text appears in the focused window.

**Troubleshooting**

- *Text goes to the wrong window:* The pedal sends keystrokes to the focused window. Click into the note field before dictating.
- *Duplicate start events:* Some systems auto-repeat a held key. Disable key repeat in the remapper for that key.
- *Bluetooth pedal drops out:* Keep the pedal within range and re-pair it. Prefer USB in treatment rooms where reliability matters.

**Data handling**

Dictation audio and transcripts contain patient health information. Confirm where the vendor processes and stores audio, and whether a data processing agreement or business associate agreement applies. Disable audio retention if the app offers it, and keep transcripts inside the practice's record system.
