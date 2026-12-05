"""Demo notes for the bundled sample transcript.

Used by Demo mode so the UI works end to end with no API key and no
network call to YouTube. The notes match sample_data/sample_transcript.json
("How the Human Brain Learns New Skills") and are in English only.
"""

DEMO_VIDEO_URL = "https://www.youtube.com/watch?v=aBcDeFgHiJk"

DEMO_NOTES = {
    "title": "How the Human Brain Learns New Skills",
    "tldr": [
        "Learning builds a physical pathway in the brain, and repetition plus sleep makes that pathway faster and stronger.",
        "Short, spaced practice sessions beat one long session, and making mistakes actually helps the memory stick.",
        "Break a skill into small chunks, get specific feedback, and practise a little every day.",
    ],
    "key_takeaways": [
        "Repeating a skill strengthens the neural pathway behind it — this is called long-term potentiation.",
        "Myelin wraps the pathway and speeds up the signal; most of it is built while you sleep.",
        "In one study, people who slept after practice played 20% faster the next day; the group that stayed up did not improve.",
        "Ten minutes a day for five days beats fifty minutes in one day — spacing forces the brain to rebuild the pathway each time.",
        "Mistakes are useful: correcting an error makes the correction stick better than a clean run.",
        "The brain can only hold about four new chunks at once, so break a skill into small pieces.",
        "Immediate, specific feedback tells the brain exactly what to fix.",
    ],
    "timestamped_notes": [
        {
            "time_seconds": 12,
            "timestamp": "00:12",
            "text": "A new skill starts as a weak pathway between neurons, like a trail through tall grass.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=12s",
        },
        {
            "time_seconds": 47,
            "timestamp": "00:47",
            "text": "Myelin is a fatty layer that wraps the pathway and makes the signal travel faster.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=47s",
        },
        {
            "time_seconds": 68,
            "timestamp": "01:08",
            "text": "Sleep is when most myelin is built — skipping sleep after practice keeps much less of what you learned.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=68s",
        },
        {
            "time_seconds": 92,
            "timestamp": "01:32",
            "text": "The group that slept after practice played 20% faster the next day; the group that stayed up did not improve.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=92s",
        },
        {
            "time_seconds": 145,
            "timestamp": "02:25",
            "text": "Ten minutes a day for five days beats fifty minutes in one day — this is spaced repetition.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=145s",
        },
        {
            "time_seconds": 198,
            "timestamp": "03:18",
            "text": "Getting something wrong and then correcting it sticks far better than a clean run.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=198s",
        },
        {
            "time_seconds": 250,
            "timestamp": "04:10",
            "text": "Your brain can only hold about four new chunks at once — learn one chunk, then add the next.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=250s",
        },
        {
            "time_seconds": 332,
            "timestamp": "05:32",
            "text": "The best feedback is immediate and specific, not just 'good job'.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=332s",
        },
        {
            "time_seconds": 412,
            "timestamp": "06:52",
            "text": "By day twenty of daily practice, typing had moved from conscious effort to automatic processing.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=412s",
        },
        {
            "time_seconds": 465,
            "timestamp": "07:45",
            "text": "Three things to remember: sleep after practice, space your sessions, and welcome mistakes.",
            "url": "https://www.youtube.com/watch?v=aBcDeFgHiJk&t=465s",
        },
    ],
    "action_items": [
        "Pick one skill and practise it for ten minutes today, then sleep on it.",
        "Split the skill into one small chunk and master that chunk before adding the next.",
        "After each practice session, write down one specific mistake and how you fixed it.",
        "Schedule five short sessions this week instead of one long session.",
    ],
    "glossary": [
        {
            "term": "Long-term potentiation",
            "definition": "The process by which repeated activity strengthens the connection between neurons.",
        },
        {
            "term": "Myelin",
            "definition": "A fatty layer that wraps a neural pathway and makes signals travel faster.",
        },
        {
            "term": "Spaced repetition",
            "definition": "Learning in short sessions spread over days, so the brain rebuilds the memory each time.",
        },
        {
            "term": "Desirable difficulty",
            "definition": "A task that is a little too hard, which makes learning stick better than an easy task.",
        },
    ],
}
