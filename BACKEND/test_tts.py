from pathlib import Path

from app.services.tts_service import tts_service


def main():

    print("\n========== AROMA TTS TEST ==========\n")

    speaker_path = input(
        "Enter reference voice recording path: "
    ).strip().strip('"')

    text = input(
        "\nEnter text for AROMA to speak: "
    ).strip()

    language = input(
        "\nSelect language (en/hi): "
    ).strip().lower()

    if language not in ["en", "hi"]:
        print("Invalid language. Use en or hi.")
        return

    output_path = (
        Path(__file__).resolve().parent
        / "generated_audio"
        / "test_output.wav"
    )

    try:
        print("\nAROMA is generating speech...")

        result = tts_service.generate_speech(
            text=text,
            speaker_wav=speaker_path,
            output_path=str(output_path),
            language=language
        )

        print("\nSpeech generated successfully!")
        print(f"Audio saved at: {result}")

    except Exception as error:
        print(f"\nTTS Error: {error}")


if __name__ == "__main__":
    main()