"""Makes the narration clips for record_demo_video.py with ElevenLabs.

    ELEVENLABS_API_KEY=... VOICE_ID=... python docs/releases/voice_over.py

Writes one mp3 per scene to VOICE_DIR (default voice). Existing clips are kept; delete one to remake it.
"""

import json
import os
import pathlib
import urllib.request

KEY = os.environ["ELEVENLABS_API_KEY"]
VOICE_ID = os.environ["VOICE_ID"]
MODEL = os.environ.get("MODEL", "eleven_multilingual_v2")
OUT = pathlib.Path(os.environ.get("VOICE_DIR", "voice"))
SCENES = json.loads((pathlib.Path(__file__).parent / "demo_video_script.json").read_text())


def speak(text: str) -> bytes:
	body = {
		"text": text,
		"model_id": MODEL,
		"voice_settings": {
			"stability": 0.5,
			"similarity_boost": 0.8,
			"style": 0.15,
			"use_speaker_boost": True,
		},
	}
	request = urllib.request.Request(
		f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}?output_format=mp3_44100_128",
		data=json.dumps(body).encode(),
		headers={
			"xi-api-key": KEY,
			"Content-Type": "application/json",
			"Accept": "audio/mpeg",
			"User-Agent": "voice-over-script/1.0",
		},
	)
	with urllib.request.urlopen(request, timeout=120) as response:
		return response.read()


OUT.mkdir(exist_ok=True)
for scene in SCENES:
	clip = OUT / f"{scene['name']}.mp3"
	if not clip.exists():
		clip.write_bytes(speak(scene["text"]))
		print("made", clip)
