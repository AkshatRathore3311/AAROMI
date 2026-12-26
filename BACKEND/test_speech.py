from app.services.speech_service import speech_service


def main():
    audio_path = input("Enter audio file path: ").strip().strip('"')

    print("\nAAROMI is listening to your recording...")

    try:
        result = speech_service.transcribe_audio(audio_path)

        print("\nRecognized Speech:")
        print(result)

    except Exception as error:
        print(f"\nSpeech Recognition Error: {error}")


if __name__ == "__main__":
    main()