from faster_whisper import WhisperModel


class SpeechRecognitionService:

    def __init__(self):
        # Load Whisper model
        self.model = WhisperModel(
            "small",
            device="cpu",
            compute_type="int8"
        )

    def transcribe_audio(self, audio_path: str) -> str:
        """
        Convert an audio file into text.
        Supports multilingual speech.
        """

        segments, info = self.model.transcribe(
            audio_path,
            beam_size=5,
            language=None
        )

        transcription = " ".join(
            segment.text.strip()
            for segment in segments
        )

        return transcription.strip()


# Initialize speech recognition service
speech_service = SpeechRecognitionService()