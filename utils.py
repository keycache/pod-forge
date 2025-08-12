import functools
import hashlib
import os
import pickle
import re
import time
from typing import Optional

import numpy as np
import soundfile as sf


def to_kebab_case(input_string: str, limit=50) -> str:
    input_string = str(input_string)
    cleaned_string = re.sub(r"[^a-zA-Z0-9\s_]", "", input_string)
    kebab_string = re.sub(r"[_\s]+", "-", cleaned_string)
    return kebab_string.lower()[:limit]


def make_directory(path: str):
    os.makedirs(path, exist_ok=True)


def concatenate_wav_files(file_paths, output_path) -> str:
    audio_data = []
    samplerate = None
    channels = None

    for i, file_path in enumerate(file_paths):
        data, sr = sf.read(file_path)

        if i == 0:
            samplerate = sr
            channels = data.shape[1] if data.ndim > 1 else 1
        else:
            current_channels = data.shape[1] if data.ndim > 1 else 1
            if sr != samplerate:
                raise ValueError(f"Sample rate mismatch in {file_path} ({sr} != {samplerate})")
            if current_channels != channels:
                raise ValueError(f"Channel mismatch in {file_path} ({current_channels} != {channels})")

        audio_data.append(data)

    concatenated_audio = np.concatenate(audio_data)
    sf.write(output_path, concatenated_audio, samplerate)
    print(f"Concatenated WAV saved to: {output_path}")
    return output_path


def safe_serialize(obj):
    try:
        pickle.dumps(obj)
        return obj
    except Exception:
        if hasattr(obj, "name"):
            return f"<file:{obj.name}>"
        elif hasattr(obj, "__class__"):
            return f"<non-picklable:{obj.__class__.__name__}>"
        else:
            return "<non-picklable:unknown>"


def file_cache(cache_dir=".cache", ttl: Optional[int] = None):
    os.makedirs(cache_dir, exist_ok=True)

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Safely serialize args and kwargs
            safe_args = tuple(safe_serialize(a) for a in args)
            safe_kwargs = {k: safe_serialize(v) for k, v in kwargs.items()}
            key_data = (func.__module__, func.__qualname__, safe_args, safe_kwargs)
            key_bytes = pickle.dumps(key_data)
            key_hash = hashlib.sha256(key_bytes).hexdigest()
            cache_file = os.path.join(cache_dir, f"{key_hash}.pkl")

            # Check for cache hit
            if os.path.exists(cache_file):
                with open(cache_file, "rb") as f:
                    try:
                        timestamp, result = pickle.load(f)
                        if ttl is None or (time.time() - timestamp) < ttl:
                            return result
                        else:
                            # Cache expired
                            os.remove(cache_file)
                    except Exception:
                        os.remove(cache_file)  # Corrupt cache file

            # Run the function and cache the result with a timestamp
            result = func(*args, **kwargs)
            with open(cache_file, "wb") as f:
                pickle.dump((time.time(), result), f)
            return result

        # Add manual cache invalidation helper
        def invalidate_cache(*args, **kwargs):
            safe_args = tuple(safe_serialize(a) for a in args)
            safe_kwargs = {k: safe_serialize(v) for k, v in kwargs.items()}
            key_data = (func.__module__, func.__qualname__, safe_args, safe_kwargs)
            key_hash = hashlib.sha256(pickle.dumps(key_data)).hexdigest()
            cache_file = os.path.join(cache_dir, f"{key_hash}.pkl")
            if os.path.exists(cache_file):
                os.remove(cache_file)

        def clear_all_cache():
            for fname in os.listdir(cache_dir):
                if fname.endswith(".pkl"):
                    os.remove(os.path.join(cache_dir, fname))

        wrapper.invalidate_cache = invalidate_cache
        wrapper.clear_all_cache = clear_all_cache
        return wrapper

    return decorator


def get_file_contents(file_path: str) -> str:
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()
