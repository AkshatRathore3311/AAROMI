import os
from pathlib import Path

import torch
from TTS.api import TTS


class TextToSpeechService:

    MODEL_NAME = "tts_models/multilingual/multi-dataset/xtts_v2"

    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None

        print(f"AROMA TTS device: {self.device}")

    def load_model(self):
        """
        Load XTTS-v2 only when speech generation is requested.
        """

        if self.model is None:
            print("Loading XTTS-v2 model...")

            self.model = TTS(
                model_name=self.MODEL_NAME,
                progress_bar=True
            ).to(self.device)

            print("XTTS-v2 loaded successfully!")

    def generate_speech(
        self,
        text: str,
        speaker_wav: str,
        output_path: str = "generated_speech.wav",
        language: str = "en"
    ) -> str:
        """
        Convert text into speech using a reference voice recording.
        """

        if not text or not text.strip():
            raise ValueError("Text cannot be empty.")

        reference_path = Path(speaker_wav)

        if not reference_path.is_file():
            raise FileNotFoundError(
                f"Voice reference file not found: {speaker_wav}"
            )

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        self.load_model()

        try:
            self.model.tts_to_file(
                text=text,
                speaker_wav=str(reference_path),
                language=language,
                file_path=str(output_file),
                split_sentences=True
            )

            return str(output_file.resolve())

        except Exception as error:
            raise RuntimeError(
                f"AROMA speech generation failed: {error}"
            ) from error


# Shared service instance
tts_service = TextToSpeechService()