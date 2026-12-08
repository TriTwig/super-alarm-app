# Super Alarm App

An alarm clock for heavy sleepers, with a calm start to the day built in.
Final project for CIS 1051 (Intro to Problem Solving and Programming in Python), Temple University, Fall 2026.
By Tri Nguyen (TriTwig), 2026.

## Video walkthrough

VIDEO_URL_HERE

## What it does

- **Alarms**: add as many alarms as you like, toggle them on and off, delete them, or test one right now.
- **Music**: choose your own mp3, wav or m4a file to wake up to. Preview it before bed.
- **Planner**: keep a morning to-do list. It pops up when the alarm rings, next to a short calm tip.
- **Breathing**: guided box breathing, 4-7-8 and calm 5-5 timers to settle a loud mind.

## Run it

Needs Python 3 only (tkinter ships with Python). No pip installs.

```
python main.py
```

Audio plays through the system player: `afplay` on macOS, the default player on Windows, `ffplay`/`mpg123`/`aplay` on Linux.
Your alarms, track and planner are saved in `data.json` next to the app.

## Files

- `main.py`: the whole app
- `proposal.md`: the original proposal
- `status.md`: progress report

## Open source

Anyone can fork it and customize it. Ideas for next steps: video wake-ups, daily summaries, a mobile version.
