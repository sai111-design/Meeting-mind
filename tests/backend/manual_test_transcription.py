"""Manual test for the transcription engine.

Usage:
    python -m tests.backend.manual_test_transcription <path_to_audio_file>

If you don't have an audio file, record a ~30-second clip:
    - On Windows: Voice Recorder app → save as .m4a
    - On Mac/Linux: `arecord -d 30 -f cd test.wav` or QuickTime → save as .m4a
    - Or use any .wav/.mp3/.m4a/.ogg/.flac file
"""

import sys
import time


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    audio_path = sys.argv[1]

    from backend.transcription.whisper_engine import transcribe_audio

    print(f"Transcribing: {audio_path}")
    start = time.perf_counter()
    result = transcribe_audio(audio_path)
    elapsed = time.perf_counter() - start

    print(f"\n--- Full Text ({len(result['full_text'])} chars) ---")
    print(result["full_text"][:500])
    if len(result["full_text"]) > 500:
        print(f"... ({len(result['full_text']) - 500} more chars)")

    print(f"\n--- Segments ({len(result['segments'])}) ---")
    for seg in result["segments"][:10]:
        print(f"  [{seg['start_s']:6.1f}s → {seg['end_s']:6.1f}s]  {seg['text']}")
    if len(result["segments"]) > 10:
        print(f"  ... ({len(result['segments']) - 10} more segments)")

    print(f"\nTotal time: {elapsed:.1f}s")


if __name__ == "__main__":
    main()
