import { useRef, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:8000/api/v1/voice/ask";

function App() {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [reply, setReply] = useState("");
  const [error, setError] = useState("");

  const mediaRecorderRef = useRef(null);
  const streamRef = useRef(null);
  const audioChunksRef = useRef([]);

  // Start microphone recording
  async function startRecording() {
    try {
      setError("");
      setTranscript("");
      setReply("");

      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Microphone access requires HTTPS or localhost.");
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
      });

      streamRef.current = stream;
      audioChunksRef.current = [];

      const mediaRecorder = new MediaRecorder(stream);

      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        const audioBlob = new Blob(audioChunksRef.current, {
          type: mediaRecorder.mimeType,
        });

        // Release microphone
        stream.getTracks().forEach((track) => track.stop());
        streamRef.current = null;

        if (audioBlob.size === 0) {
          setError("No audio was recorded. Please try again.");
          setIsProcessing(false);
          return;
        }

        await sendAudioToBackend(audioBlob);
      };

      mediaRecorder.start();
      setIsRecording(true);

    } catch (err) {
      setError(err.message || "Unable to access microphone.");
      console.error("Microphone Error:", err);
    }
  }

  // Stop microphone recording
  function stopRecording() {
    if (
      mediaRecorderRef.current &&
      mediaRecorderRef.current.state === "recording"
    ) {
      setIsRecording(false);
      setIsProcessing(true);
      mediaRecorderRef.current.stop();
    }
  }

  // Send recorded audio to FastAPI
  async function sendAudioToBackend(audioBlob) {
    try {
      const formData = new FormData();

      const extension = audioBlob.type.includes("webm")
        ? "webm"
        : audioBlob.type.includes("mp4")
          ? "m4a"
          : "wav";

      formData.append(
        "audio",
        audioBlob,
        `recording.${extension}`
      );

      const response = await fetch(API_URL, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "AAROMI could not process your voice."
        );
      }

      setTranscript(data.transcript);
      setReply(data.reply);

    } catch (err) {
      setError(err.message || "Something went wrong.");
      console.error("AAROMI Error:", err);

    } finally {
      setIsProcessing(false);
    }
  }

  return (
    <main className="app-container">

      {/* Header */}
      <header className="header">
        <div className="logo">A</div>
        <h1>AAROMI</h1>
        <span className="subtitle">
          PERSONAL AI ASSISTANT
        </span>
      </header>

      {/* Main Voice Interface */}
      <section className="voice-section">

        <div className={`voice-orb ${isRecording ? "active" : ""}`}>
          <div className="orb-inner">
            <span>AI</span>
          </div>
        </div>

        <h2>
          {isRecording
            ? "I'm listening..."
            : isProcessing
              ? "Thinking..."
              : "Ready when you are"}
        </h2>

        <p className="description">
          {isRecording
            ? "Speak naturally. Press stop when you're finished."
            : isProcessing
              ? "AAROMI is processing your request."
              : "Press the microphone and start speaking."}
        </p>

        {/* Microphone Button */}
        <button
          className={`mic-button ${isRecording ? "recording" : ""}`}
          onClick={isRecording ? stopRecording : startRecording}
          disabled={isProcessing}
          aria-label={isRecording ? "Stop recording" : "Start recording"}
        >
          {isRecording ? "■" : "🎙"}
        </button>

        <p className="button-label">
          {isRecording
            ? "STOP RECORDING"
            : isProcessing
              ? "PLEASE WAIT"
              : "START SPEAKING"}
        </p>

        {/* Error */}
        {error && (
          <div className="error-box">
            {error}
          </div>
        )}

        {/* Recognized Speech */}
        {transcript && (
          <div className="transcript-box">
            <h3>YOU SAID</h3>
            <p>{transcript}</p>
          </div>
        )}

        {/* Gemini Response */}
        {reply && (
          <div className="transcript-box">
            <h3>AAROMI'S RESPONSE</h3>
            <p>{reply}</p>
          </div>
        )}

      </section>

      {/* Footer */}
      <footer>
        <span className="status-dot"></span>
        AAROMI SYSTEM
        <span className="footer-divider">|</span>
        VOICE INPUT ENABLED
      </footer>

    </main>
  );
}

export default App;