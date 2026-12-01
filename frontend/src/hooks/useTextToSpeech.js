import { useCallback, useEffect, useMemo, useRef, useState } from "react";

export function useTextToSpeech({ defaultRate = 1, defaultPitch = 1, defaultVolume = 1 } = {}) {
  const supported = typeof window !== "undefined" && "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
  const [voices, setVoices] = useState([]);
  const [speaking, setSpeaking] = useState(false);
  const [paused, setPaused] = useState(false);
  const [error, setError] = useState("");
  const utteranceRef = useRef(null);

  const refreshVoices = useCallback(() => {
    if (!supported) return;
    const list = window.speechSynthesis.getVoices() || [];
    setVoices(list);
  }, [supported]);

  useEffect(() => {
    if (!supported) return;
    refreshVoices();
    window.speechSynthesis.addEventListener?.("voiceschanged", refreshVoices);
    // Some browsers need a delayed read.
    const t = setTimeout(refreshVoices, 300);
    return () => {
      clearTimeout(t);
      window.speechSynthesis.removeEventListener?.("voiceschanged", refreshVoices);
    };
  }, [supported, refreshVoices]);

  const cancel = useCallback(() => {
    if (!supported) return;
    try {
      window.speechSynthesis.cancel();
    } catch {
      // ignore
    }
    setSpeaking(false);
    setPaused(false);
  }, [supported]);

  const speak = useCallback(
    (text, opts = {}) => {
      const content = String(text || "").trim();
      if (!content) return false;
      if (!supported) {
        setError("Text-to-speech is not supported in this browser.");
        return false;
      }

      try {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(content);
        utteranceRef.current = utterance;

        if (opts.voiceURI) {
          const voice = voices.find((v) => v.voiceURI === opts.voiceURI || v.name === opts.voiceURI);
          if (voice) utterance.voice = voice;
        }
        if (opts.lang) utterance.lang = opts.lang;
        utterance.rate = typeof opts.rate === "number" ? opts.rate : defaultRate;
        utterance.pitch = typeof opts.pitch === "number" ? opts.pitch : defaultPitch;
        utterance.volume = typeof opts.volume === "number" ? opts.volume : defaultVolume;

        utterance.onstart = () => {
          setError("");
          setSpeaking(true);
          setPaused(false);
        };
        utterance.onend = () => {
          setSpeaking(false);
          setPaused(false);
        };
        utterance.onerror = (e) => {
          const code = e?.error || "tts_error";
          if (code !== "canceled" && code !== "interrupted") {
            setError(`Text-to-speech error: ${code}`);
          }
          setSpeaking(false);
          setPaused(false);
        };

        window.speechSynthesis.speak(utterance);
        return true;
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to start text-to-speech.");
        setSpeaking(false);
        setPaused(false);
        return false;
      }
    },
    [supported, voices, defaultRate, defaultPitch, defaultVolume]
  );

  useEffect(() => {
    return () => {
      if (supported) {
        try {
          window.speechSynthesis.cancel();
        } catch {
          // ignore
        }
      }
    };
  }, [supported]);

  const voiceOptions = useMemo(
    () =>
      voices.map((v) => ({
        name: v.name,
        lang: v.lang,
        voiceURI: v.voiceURI,
        localService: v.localService,
        label: `${v.name} (${v.lang})${v.localService ? " - local" : ""}`
      })),
    [voices]
  );

  return {
    supported,
    voices: voiceOptions,
    speaking,
    paused,
    error,
    speak,
    cancel,
    refreshVoices
  };
}
