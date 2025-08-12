import argparse
import os
from typing import Optional

import soundfile as sf
from dotenv import load_dotenv
from google import genai
from google.genai import types
from kittentts import KittenTTS

from constants import (
    AVAILABLE_VOICES,
    DEFAULT_SAMPLERATE,
    GEMINI_FLASH_LITE_MODEL_NAME,
    GEMINI_PRO_MODEL_NAME,
    KITTEN_MODEL_NAME,
    MAX_OUTPUT_TOKENS,
    ONE_DAY,
    RESPONSE_MIME_TYPE,
    TARGET_AUDIO_PATH,
)
from models import Conversation
from prompts import SYSTEM_PROMPT, get_user_prompt
from utils import (
    concatenate_wav_files,
    file_cache,
    get_file_contents,
    make_directory,
    to_kebab_case,
)

load_dotenv()
TTS_MODEL = KittenTTS(KITTEN_MODEL_NAME)


@file_cache(cache_dir=".cache", ttl=ONE_DAY)
def get_conversation(
    participant_count: int,
    text: str,
    duration: int = 2 * 60,
    model_name: str = GEMINI_FLASH_LITE_MODEL_NAME,
    max_output_tokens: int = MAX_OUTPUT_TOKENS,
) -> Conversation:
    """
    Get a conversation simulation based on the input parameters.
    participant_count: The number of participants in the conversation.
    text: The initial text to start the conversation.
    duration: The duration of the conversation in seconds.
    """
    user_prompt = get_user_prompt(participant_count, text, duration=duration)
    client = genai.Client(api_key=os.getenv("GENAI_API_KEY"))

    print(f"Sending request to {model_name}")

    response = client.models.generate_content(
        model=model_name,
        config=types.GenerateContentConfig(
            max_output_tokens=max_output_tokens,
            response_schema=Conversation,
            system_instruction=SYSTEM_PROMPT,
            response_mime_type=RESPONSE_MIME_TYPE,
        ),
        contents=user_prompt,
    )

    return response.parsed


@file_cache(cache_dir=".cache", ttl=ONE_DAY)
def synthesize_conversation(
    conversation: Conversation, speed: float = 1.25, target_audio_path: Optional[str] = None
) -> str:
    """
    Synthesize the conversation into a coherent summary.
    """
    audio_paths = []
    title = to_kebab_case(conversation.title)
    base_dir = os.path.join(TARGET_AUDIO_PATH, title)
    make_directory(base_dir)

    print(f"Generating audio for conversation: {conversation.title} at {base_dir}")

    for i, dialogue in enumerate(conversation.dialogues):
        print(
            f"Generating audio for dialogue {i+1}/{len(conversation.dialogues)}: (Speaker ID: {dialogue.speaker_id}) {dialogue.text}"
        )
        text, speaker_id = dialogue.text, dialogue.speaker_id
        audio = TTS_MODEL.generate(text, voice=AVAILABLE_VOICES[speaker_id], speed=speed)
        audio_path = os.path.join(base_dir, f"output_{i}_{speaker_id}.wav")
        sf.write(audio_path, audio, DEFAULT_SAMPLERATE)
        audio_paths.append(audio_path)
    print(f"Audio generation complete. Files saved to: {base_dir}")

    target_audio_path = target_audio_path or os.path.join(base_dir, f"{title}.wav")
    synth_audio_path = concatenate_wav_files(audio_paths, target_audio_path)

    return synth_audio_path


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Synthesize a simulated conversation into an audio file.")
    parser.add_argument(
        "--participant-count",
        "-p",
        type=int,
        default=2,
        help="Number of participants in the simulated conversation (default: 2)",
    )
    parser.add_argument(
        "--text-path",
        "-t",
        type=str,
        default=None,
        help="Path to a UTF-8 text file path used as the seed/topic for the conversation (default: uses SAMPLE_CONVERSATION)",
    )
    parser.add_argument(
        "--target-audio-path",
        "-o",
        type=str,
        default=None,
        help=f"Optional output .wav path for the final synthesized audio (default: {TARGET_AUDIO_PATH}/<kebab_title>/<kebab_title>.wav)",
    )

    args = parser.parse_args()

    # Read seed text from file if provided; otherwise fall back to SAMPLE_CONVERSATION
    if args.text_path:
        if not os.path.isfile(args.text_path):
            parser.error(f"--text-path must be a path to a readable text file. Not found: {args.text_path}")
        try:
            seed_text = get_file_contents(args.text_path)
        except Exception as e:
            parser.error(f"Failed to read --text-path file '{args.text_path}': {e}")
    else:
        seed_text = get_file_contents("data/test_data.txt")
    conversation = get_conversation(
        participant_count=args.participant_count,
        text=seed_text,
        model_name=GEMINI_PRO_MODEL_NAME,
    )
    audio_path = synthesize_conversation(conversation, target_audio_path=args.target_audio_path)
    print(f"Generated conversation audio: {audio_path}")
