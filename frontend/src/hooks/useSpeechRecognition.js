import { useCallback, useEffect, useRef, useState } from "react";

function getSpeechRecognitionConstructor() {
  if (typeof window === "undefined") return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

export function useSpeechRecognition({
  language = "en-IN",
  continuous = true,
  interimResults = true,
  onFinalTranscript
} = {}) {
  const SpeechRecognition = getSpeechRecognitionConstructor();
  const supported = Boolean(SpeechRecognition);

  const [listening, setListening] = useState(false);
  const [interimTranscript, setInterimTranscript] = useState("");
  const [error, setError] = useState("");
  const [statusText, setStatusText] = useState(supported ? "Ready" : "Speech recognition not supported in this browser");

  const recognitionRef = useRef(null);
  const shouldListenRef = useRef(false);
  const languageRef = useRef(language);
  const onFinalRef = useRef(onFinalTranscript);

  useEffect(() => {
    languageRef.current = language;
  }, [language]);

  useEffect(() => {
    onFinalRef.current = onFinalTranscript;
  }, [onFinalTranscript]);

  const stopRecognitionInstance = useCallback(() => {
    const rec = recognitionRef.current;
    if (!rec) return;
    try {
      rec.onresult = null;
      rec.onerror = null;
      rec.onend = null;
      rec.stop();
    } catch {
      // ignore stop errors during cleanup
    }
    recognitionRef.current = null;
  }, []);

  const createAndStart = useCallback(() => {
    if (!SpeechRecognition || !shouldListenRef.current) return;

    stopRecognitionInstance();

    const recognition = new SpeechRecognition();
    recognition.lang = languageRef.current || "en-IN";
    recognition.continuous = continuous;
    recognition.interimResults = interimResults;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
      setListening(true);
      setError("");
      setStatusText("Listening...");
    };

    recognition.onresult = (event) => {
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        const transcript = (result[0]?.transcript || "").trim();
        if (!transcript) continue;
        if (result.isFinal) {
          setInterimTranscript("");
          if (onFinalRef.current) onFinalRef.current(transcript);
        } else {
          interim += `${transcript} `;
        }
      }
      if (interim.trim()) setInterimTranscript(interim.trim());
    };

    recognition.onerror = (event) => {
      const code = event?.error || "unknown_error";
      let message = `Speech recognition error: ${code}`;
      if (code === "not-allowed" || code === "service-not-allowed") {
        message = "Microphone permission denied. Allow mic access in browser/site settings and try again.";
        shouldListenRef.current = false;
      } else if (code === "no-speech") {
        message = "No speech detected. Listening will continue if enabled.";
      } else if (code === "audio-capture") {
        message = "No microphone detected. Check your microphone device and permissions.";
        shouldListenRef.current = false;
      } else if (code === "network") {
        message = "Speech recognition network error. Check internet connection (browser STT may require it).";
      }
      setError(message);
      setStatusText(message);
    };

    recognition.onend = () => {
      setListening(false);
      recognitionRef.current = null;
      if (shouldListenRef.current) {
        // Restart to maintain continuous listening experience.
        setTimeout(() => {
          if (shouldListenRef.current) createAndStart();
        }, 250);
      } else {
        setInterimTranscript("");
        setStatusText(supported ? "Ready" : "Speech recognition not supported in this browser");
      }
    };

    recognitionRef.current = recognition;
    try {
      recognition.start();
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to start speech recognition.";
      setError(message);
      setStatusText(message);
      setListening(false);
      recognitionRef.current = null;
    }
  }, [SpeechRecognition, continuous, interimResults, stopRecognitionInstance, supported]);

  const startListening = useCallback(() => {
    if (!supported) {
      const message = "Speech recognition is not supported in this browser. Use Chrome or Microsoft Edge on Windows.";
      setError(message);
      setStatusText(message);
      return false;
    }
    shouldListenRef.current = true;
    setError("");
    createAndStart();
    return true;
  }, [supported, createAndStart]);

  const stopListening = useCallback(() => {
    shouldListenRef.current = false;
    setInterimTranscript("");
    stopRecognitionInstance();
    setListening(false);
    setStatusText("Stopped");
  }, [stopRecognitionInstance]);

  useEffect(() => {
    return () => {
      shouldListenRef.current = false;
      stopRecognitionInstance();
    };
  }, [stopRecognitionInstance]);

  return {
    supported,
    listening,
    interimTranscript,
    error,
    statusText,
    startListening,
    stopListening,
    setLanguage: (lang) => {
      languageRef.current = lang;
    }
  };
}
