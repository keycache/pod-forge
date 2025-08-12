# Pod Forge

> Convert raw notes, chat logs, or markdown into casual, multi-voice podcast conversations.


## Why I’m Building This

I’ve always found that I learn best through audio cues and conversation. Whether I’m commuting, working out, or just doing something hands-free, listening helps me absorb information far better than reading. That’s what sparked the idea for this tool.

I wanted a way to take any kind of text—be it a chat with an AI, some raw notes, or even markdown content—and turn it into something that sounds like a podcast. Not just robotic narration, but natural, engaging dialogue between multiple voices, like a group of friends or panelists talking through a topic.

## What the Tool Does

The tool I’m building:
- Accepts any format of input—raw conversations, markdown, chats, notes, etc.
- Converts it into a light, focused, podcast-style conversation
- Distributes the dialogue among a chosen number of participants (I choose how many)
- Outputs a structured JSON format that makes it easy to generate synthetic audio later using TTS or voice cloning
- Uses Kitten TTS(extremely lightweight) to synthesize audio based on the conversations represented in the structured JSON

## Usage


`python agent.py --participant-count 2`

`python agent.py --participant-count 2 --text-path data/test_data.txt --target-audio-path .data/audio/out.wav`