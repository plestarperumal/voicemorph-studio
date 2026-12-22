import { useEffect, useRef, useState } from "react";
import {
  AudioLines,
  Check,
  Download,
  FileAudio,
  FileVideo,
  KeyRound,
  Loader2,
  Mic,
  Play,
  Plus,
  RefreshCw,
  Settings,
  Sparkles,
  Square,
  Trash2,
  Upload,
  UserCheck,
  Volume2,
  Wand2,
} from "lucide-react";

const STYLE_CHIPS = [
  "natural and conversational",
  "warm and friendly",
  "dramatic and cinematic",
  "cheerful and energetic",
  "calm and soothing",
  "monotone robotic AI",
];

const FX_PRESETS = [
  { id: "tremolo", name: "Tremolo / Shaky", pitch: 0, tempo: 1.0, desc: "Wobbly / vibrato voice effect" },
  { id: "chipmunk", name: "Chipmunk / High", pitch: 6, tempo: 1.05, desc: "Funny high-pitched voice (+6 st)" },
  { id: "deep_bass", name: "Deep Bass / Monster", pitch: -5, tempo: 0.95, desc: "Heavy deep voice (-5 st)" },
  { id: "robot", name: "Robot / Vocoder", pitch: 0, tempo: 1.0, desc: "Metallic robotic modulation" },
  { id: "echo", name: "Cave / Echo", pitch: 0, tempo: 1.0, desc: "Spacious room echo effect" },
  { id: "radio", name: "Radio / Phone", pitch: 0, tempo: 1.0, desc: "Walkie-talkie bandpass filter" },
];

const DEFAULT_PRESETS = [
  { id: "ta-IN-ValluvarNeural", name: "Valluvar (Tamil IN)", category: "Tamil", description: "Natural Tamil male voice (India)." },
  { id: "ta-IN-PallaviNeural", name: "Pallavi (Tamil IN)", category: "Tamil", description: "Clear Tamil female voice (India)." },
  { id: "ta-LK-KumarNeural", name: "Kumar (Tamil LK)", category: "Tamil", description: "Expressive Tamil male voice (Sri Lanka)." },
  { id: "ta-LK-SaranyaNeural", name: "Saranya (Tamil LK)", category: "Tamil", description: "Warm Tamil female voice (Sri Lanka)." },
  { id: "ta-MY-SuryaNeural", name: "Surya (Tamil MY)", category: "Tamil", description: "Friendly Tamil male voice (Malaysia)." },
  { id: "ta-MY-KaniNeural", name: "Kani (Tamil MY)", category: "Tamil", description: "Sweet Tamil female voice (Malaysia)." },
  { id: "ta-SG-AnbuNeural", name: "Anbu (Tamil SG)", category: "Tamil", description: "Steady Tamil male voice (Singapore)." },
  { id: "ta-SG-VenbaNeural", name: "Venba (Tamil SG)", category: "Tamil", description: "Gentle Tamil female voice (Singapore)." },
  { id: "ta_comedy_fast", name: "Tamil Comedy / Lively", category: "Tamil", description: "Fast, energetic comedy dialogue tone." },
  { id: "ta_monkey_funny", name: "Tamil Funny / Monkey High", category: "Tamil", description: "Funny high-pitched cartoon / monkey tone." },
  { id: "ta_mass_deep", name: "Tamil Mass / Deep Trailer", category: "Tamil", description: "Deep cinematic movie trailer / mass voice." },
  { id: "ta_villain_monster", name: "Tamil Villain / Monster", category: "Tamil", description: "Heavy, scary villain / monster bass voice." },
  { id: "ta_thatha_old", name: "Tamil Thatha (Old Man)", category: "Tamil", description: "Slow, deep elderly grandfather voice." },
  { id: "ta_paati_old", name: "Tamil Paati (Grandma)", category: "Tamil", description: "Gentle, slow grandmother storytelling tone." },
  { id: "ta_child_cute", name: "Tamil Cute Child / Kid", category: "Tamil", description: "Playful, bright young child voice." },
  { id: "ta_youth_reels", name: "Tamil Youth / Reels", category: "Tamil", description: "Upbeat social media / Reels creator tone." },
  { id: "ta_story_emotional", name: "Tamil Emotional / Story", category: "Tamil", description: "Soft, calm storytelling & emotional tone." },
  { id: "ta_news_formal", name: "Tamil News Anchor", category: "Tamil", description: "Crisp, clear formal news reader tone." },
  { id: "ta_tirunelveli_male", name: "Tirunelveli Tamil (Male)", category: "Tamil", description: "Warm, grounded Nellai / Tirunelveli male tone." },
  { id: "ta_tirunelveli_female", name: "Tirunelveli Tamil (Female)", category: "Tamil", description: "Friendly, natural Nellai / Tirunelveli female tone." },
  { id: "ta_tirunelveli_comedy", name: "Tirunelveli Comedy (Lively)", category: "Tamil", description: "Playful, expressive Tirunelveli comedy dialogue tone." },
  { id: "en-US-GuyNeural", name: "Guy (Deep Male)", category: "Male", description: "Deep, steady English male neural voice." },
  { id: "en-US-ChristopherNeural", name: "Christopher (Narrator)", category: "Male", description: "Authoritative storytelling male voice." },
  { id: "en-IN-PrabhatNeural", name: "Prabhat (Indian Male)", category: "Male", description: "Natural Indian English male voice." },
  { id: "en-US-AriaNeural", name: "Aria (Expressive)", category: "Female", description: "Bright, expressive English female voice." },
  { id: "en-US-JennyNeural", name: "Jenny (Natural)", category: "Female", description: "Friendly, conversational female voice." },
  { id: "en-IN-NeerjaNeural", name: "Neerja (Indian Female)", category: "Female", description: "Clear Indian English female voice." },
  { id: "child_comedy", name: "Chipmunk / Child", category: "Character", description: "Playful high-pitched comic character voice." },
  { id: "deep_villain", name: "Deep Monster / Bass", category: "Character", description: "Heavy deep bass character voice." },
];

export default function App() {
  const [apiKey, setApiKey] = useState(() => localStorage.getItem("gemini_api_key") || "");
  const [backendUrl, setBackendUrl] = useState(() => localStorage.getItem("backend_url") || "");
  const [hasEnvKey, setHasEnvKey] = useState(false);
  const [showSettings, setShowSettings] = useState(false);

  // Step 1: Source media & transcript
  const [uploading, setUploading] = useState(false);
  const [job, setJob] = useState(null);
  const [transcript, setTranscript] = useState("");

  // Step 2: Target Voice
  const [presets, setPresets] = useState(DEFAULT_PRESETS);
  const [consentStatement, setConsentStatement] = useState("");
  const [customVoices, setCustomVoices] = useState([]);
  const [loadingCustom, setLoadingCustom] = useState(false);

  const [voiceTab, setVoiceTab] = useState("presets"); // "presets" | "effects" | "clone" | "design"
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [selectedVoiceId, setSelectedVoiceId] = useState("ta-IN-ValluvarNeural");
  const [fxPreset, setFxPreset] = useState("tremolo");
  const [fxPitch, setFxPitch] = useState(0);
  const [fxTempo, setFxTempo] = useState(1.0);
  const [videoResolution, setVideoResolution] = useState("original"); // "original" | "720p" | "1080p" | "4k"
  const [upscalingOnly, setUpscalingOnly] = useState(false);
  const [styleInput, setStyleInput] = useState("");
  const [ttsModel, setTtsModel] = useState("gemini-3.8-flash-tts");

  // Clone voice form
  const [cloneName, setCloneName] = useState("");
  const [cloneMode, setCloneMode] = useState("local"); // "local" | "free" | "paid"
  const [directTransfer, setDirectTransfer] = useState(true);
  const [cloneProfileNote, setCloneProfileNote] = useState("");
  const [sourceFile, setSourceFile] = useState(null);
  const [consentFile, setConsentFile] = useState(null);
  const [consentBlobUrl, setConsentBlobUrl] = useState(null);
  const [recording, setRecording] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const [cloning, setCloning] = useState(false);
  const mediaRecorderRef = useRef(null);
  const recordTimerRef = useRef(null);

  // Design voice form
  const [designName, setDesignName] = useState("");
  const [designPrompt, setDesignPrompt] = useState("");
  const [designGender, setDesignGender] = useState("neutral");
  const [designing, setDesigning] = useState(false);

  // Video character swap form
  const [swapPrompt, setSwapPrompt] = useState("");
  const [swapCharImages, setSwapCharImages] = useState([]);
  const [detectedFrameUrl, setDetectedFrameUrl] = useState(null);
  const [detectedCharacters, setDetectedCharacters] = useState([]);
  const [charReplacements, setCharReplacements] = useState({}); // { [charId]: File }
  const [analyzingChars, setAnalyzingChars] = useState(false);
  const [swapAspectRatio, setSwapAspectRatio] = useState("9:16");
  const [swapResolution, setSwapResolution] = useState("720p");
  const [swapKeepAudio, setSwapKeepAudio] = useState(true);
  const [swappingChar, setSwappingChar] = useState(false);

  // Step 3: Conversion output
  const [converting, setConverting] = useState(false);
  const [outputResult, setOutputResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState("");

  // Voice preview playback
  const [previewingId, setPreviewingId] = useState(null);
  const [loadingPreviewId, setLoadingPreviewId] = useState(null);
  const previewAudioRef = useRef(null);

  // Custom text preview for selected voice
  const [customPreviewText, setCustomPreviewText] = useState("");
  const [generatingTextPreview, setGeneratingTextPreview] = useState(false);
  const [customPreviewUrl, setCustomPreviewUrl] = useState(null);

  const isGitHubPages =
    typeof window !== "undefined" && window.location.hostname.endsWith("github.io");

  const apiUrl = (path) => {
    const base = backendUrl.trim().replace(/\/+$/, "");
    return base ? `${base}${path}` : path;
  };

  const safeJson = async (res) => {
    const ct = res.headers.get("content-type") || "";
    if (!ct.includes("application/json")) {
      throw new Error(
        "Backend server not connected. Open Settings (top-right) and set Backend API URL (e.g. http://127.0.0.1:8000)."
      );
    }
    return res.json();
  };

  const authHeaders = () => {
    const headers = {};
    if (apiKey.trim()) headers["X-Gemini-Api-Key"] = apiKey.trim();
    return headers;
  };

  useEffect(() => {
    if (isGitHubPages && !backendUrl.trim()) {
      setShowSettings(true);
      return;
    }

    fetch(apiUrl("/api/health"))
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d) setHasEnvKey(Boolean(d.has_env_key));
      })
      .catch(() => {});

    fetch(apiUrl("/api/voices/presets"))
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d?.presets) setPresets(d.presets);
        if (d?.consent_statement) setConsentStatement(d.consent_statement);
      })
      .catch(() => {});
  }, [backendUrl]);

  const fetchCustomVoices = async () => {
    setLoadingCustom(true);
    try {
      const res = await fetch(apiUrl("/api/voices/custom"), { headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        setCustomVoices(data.voices || []);
      }
    } catch {
      // ignore if key isn't set yet
    } finally {
      setLoadingCustom(false);
    }
  };

  useEffect(() => {
    if (isGitHubPages && !backendUrl.trim()) return;
    fetchCustomVoices();
  }, [hasEnvKey, apiKey, backendUrl]);

  const saveApiKey = (val) => {
    setApiKey(val);
    localStorage.setItem("gemini_api_key", val);
  };

  const saveBackendUrl = (val) => {
    setBackendUrl(val);
    localStorage.setItem("backend_url", val);
  };

  const handleMediaUpload = async (file) => {
    if (!file) return;
    setErrorMsg("");
    setOutputResult(null);
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(apiUrl("/api/transcribe"), {
        method: "POST",
        headers: authHeaders(),
        body: formData,
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      setJob(data);
      setTranscript(data.transcript || "");
      setDetectedFrameUrl(null);
      setDetectedCharacters([]);
      setCharReplacements({});
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setUploading(false);
    }
  };

  const startRecordingConsent = async () => {
    setErrorMsg("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      const chunks = [];
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunks.push(e.data);
      };
      recorder.onstop = () => {
        const blob = new Blob(chunks, { type: "audio/webm" });
        const recordedFile = new File([blob], "consent.webm", { type: "audio/webm" });
        setConsentFile(recordedFile);
        setConsentBlobUrl(URL.createObjectURL(blob));
        stream.getTracks().forEach((t) => t.stop());
      };
      mediaRecorderRef.current = recorder;
      recorder.start();
      setRecording(true);
      setRecordSeconds(0);
      recordTimerRef.current = setInterval(() => {
        setRecordSeconds((s) => s + 1);
      }, 1000);
    } catch (err) {
      setErrorMsg("Microphone access denied or unavailable: " + err.message);
    }
  };

  const stopRecordingConsent = () => {
    if (mediaRecorderRef.current && recording) {
      mediaRecorderRef.current.stop();
      setRecording(false);
      clearInterval(recordTimerRef.current);
    }
  };

  const handleCloneVoice = async (e) => {
    e.preventDefault();
    if (!sourceFile) {
      setErrorMsg("Please upload a reference voice audio or video clip.");
      return;
    }
    if (cloneMode === "paid" && !consentFile) {
      setErrorMsg("Paid Tier Biometric Replication requires a consent recording.");
      return;
    }
    setErrorMsg("");
    setCloneProfileNote("");
    setCloning(true);
    try {
      const formData = new FormData();
      formData.append("display_name", cloneName.trim() || "My Cloned Voice");
      formData.append("mode", cloneMode);
      formData.append("source_audio", sourceFile);
      if (cloneMode === "paid" && consentFile) {
        formData.append("consent_audio", consentFile);
      }

      const res = await fetch(apiUrl("/api/voices/replicate"), {
        method: "POST",
        headers: authHeaders(),
        body: formData,
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(data.detail || "Voice cloning failed");

      await fetchCustomVoices();
      setSelectedVoiceId(data.id);
      if (data.voice_profile) {
        setCloneProfileNote(`Matched voice profile: ${data.voice_profile}`);
      } else if (data.type === "local_clone") {
        setCloneProfileNote(
          `Exact local voice "${data.display_name}" cloned and selected! Click Transform Voice below.`
        );
      }
      setCloneName("");
      setSourceFile(null);
      setConsentFile(null);
      setConsentBlobUrl(null);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setCloning(false);
    }
  };

  const handleDesignVoice = async (e) => {
    e.preventDefault();
    if (!designName.trim() || !designPrompt.trim()) {
      setErrorMsg("Please enter a name and voice description.");
      return;
    }
    setErrorMsg("");
    setDesigning(true);
    try {
      const res = await fetch(apiUrl("/api/voices/design"), {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({
          display_name: designName.trim(),
          prompt: designPrompt.trim(),
          gender: designGender,
        }),
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(data.detail || "Voice design failed");

      await fetchCustomVoices();
      setSelectedVoiceId(data.id);
      setDesignName("");
      setDesignPrompt("");
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setDesigning(false);
    }
  };

  const handlePreviewVoice = async (e, voiceId) => {
    e.stopPropagation();
    setErrorMsg("");

    if (previewAudioRef.current) {
      previewAudioRef.current.pause();
      previewAudioRef.current = null;
    }
    if (previewingId === voiceId) {
      setPreviewingId(null);
      return;
    }

    setLoadingPreviewId(voiceId);
    try {
      const res = await fetch(apiUrl(`/api/voices/${encodeURIComponent(voiceId)}/preview`), {
        headers: authHeaders(),
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || "Failed to load voice preview");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);
      previewAudioRef.current = audio;
      setPreviewingId(voiceId);
      audio.onended = () => {
        setPreviewingId(null);
        URL.revokeObjectURL(url);
      };
      audio.onerror = () => {
        setPreviewingId(null);
        URL.revokeObjectURL(url);
      };
      await audio.play();
    } catch (err) {
      setErrorMsg(err.message);
      setPreviewingId(null);
    } finally {
      setLoadingPreviewId(null);
    }
  };

  const handleCustomTextPreview = async () => {
    if (!customPreviewText.trim()) {
      setErrorMsg("Please type some text to preview the selected voice.");
      return;
    }
    setErrorMsg("");
    setGeneratingTextPreview(true);
    if (customPreviewUrl) {
      URL.revokeObjectURL(customPreviewUrl);
      setCustomPreviewUrl(null);
    }
    try {
      const res = await fetch(apiUrl(`/api/voices/${encodeURIComponent(selectedVoiceId)}/preview`), {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({
          text: customPreviewText.trim(),
          style: styleInput.trim() || null,
          tts_model: ttsModel,
        }),
      });
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || "Failed to generate text preview");
      }
      const blob = await res.blob();
      setCustomPreviewUrl(URL.createObjectURL(blob));
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setGeneratingTextPreview(false);
    }
  };

  const handleDeleteVoice = async (id) => {
    setErrorMsg("");
    try {
      const res = await fetch(apiUrl(`/api/voices/${encodeURIComponent(id)}`), {
        method: "DELETE",
        headers: authHeaders(),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || "Failed to delete voice");
      }
      setCustomVoices((prev) => prev.filter((v) => v.id !== id));
      if (selectedVoiceId === id && presets.length > 0) {
        setSelectedVoiceId(presets[0].id);
      }
    } catch (err) {
      setErrorMsg(err.message);
    }
  };

  const handleConvert = async () => {
    if (!job) {
      setErrorMsg("Please upload a video or audio file first.");
      return;
    }
    const needsTranscript =
      selectedVoiceId !== "fx_effect" &&
      !(selectedVoiceId.startsWith("local_") && directTransfer);
    if (needsTranscript && !transcript.trim()) {
      setErrorMsg("Transcript text cannot be empty for text-to-speech voices. Type dialogue in Step 1.");
      return;
    }
    setErrorMsg("");
    setConverting(true);
    setOutputResult(null);
    try {
      const res = await fetch(apiUrl("/api/convert"), {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({
          job_id: job.job_id,
          transcript: transcript.trim(),
          voice_id: selectedVoiceId,
          style: styleInput.trim() || null,
          tts_model: ttsModel,
          direct_transfer: selectedVoiceId.startsWith("local_") ? directTransfer : false,
          fx_pitch: fxPitch,
          fx_tempo: fxTempo,
          fx_preset: fxPreset,
          video_resolution: videoResolution,
        }),
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(data.detail || "Conversion failed");
      setOutputResult(data);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setConverting(false);
    }
  };

  const handleUpscaleOnly = async () => {
    if (!job?.has_video) return;
    const resTarget = videoResolution === "original" ? "1080p" : videoResolution;
    setErrorMsg("");
    setUpscalingOnly(true);
    setOutputResult(null);
    try {
      const res = await fetch(apiUrl("/api/upscale"), {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify({
          job_id: job.job_id,
          video_resolution: resTarget,
        }),
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(data.detail || "Video upscale failed");
      setOutputResult(data);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setUpscalingOnly(false);
    }
  };

  const handleAnalyzeCharacters = async () => {
    if (!job?.has_video) {
      setErrorMsg("Please upload a video in Step 1 first.");
      return;
    }
    setErrorMsg("");
    setAnalyzingChars(true);
    try {
      const formData = new FormData();
      formData.append("job_id", job.job_id);
      const res = await fetch(apiUrl("/api/video/analyze-characters"), {
        method: "POST",
        headers: authHeaders(),
        body: formData,
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(data.detail || "Character analysis failed");
      setDetectedFrameUrl(data.frame_url);
      setDetectedCharacters(data.characters || []);
      setCharReplacements({});
      if (!data.characters || data.characters.length === 0) {
        setErrorMsg("No distinct characters were detected. You can still upload reference images and enter a prompt below.");
      }
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setAnalyzingChars(false);
    }
  };

  const handleCharacterSwap = async (e) => {
    e.preventDefault();
    if (!job?.has_video) {
      setErrorMsg("Please upload a video in Step 1 first.");
      return;
    }

    const ordinals = ["first", "second", "third", "fourth", "fifth", "sixth"];
    const orderedImages = [];
    const orderedCharIds = [];
    const mappingClauses = [];

    detectedCharacters.forEach((char) => {
      const file = charReplacements[char.id];
      if (file) {
        const ord = ordinals[orderedImages.length] || `#${orderedImages.length + 1}`;
        orderedImages.push(file);
        orderedCharIds.push(char.id);
        mappingClauses.push(
          `Replace ${char.label} with the character shown in the ${ord} reference image`
        );
      }
    });

    // Also include any extra standalone reference images if no per-character mapping was used
    if (orderedImages.length === 0 && swapCharImages.length > 0) {
      swapCharImages.forEach((f) => orderedImages.push(f));
    }

    let finalPrompt = swapPrompt.trim();
    if (mappingClauses.length > 0) {
      const mappingText = `${mappingClauses.join(". ")}. Keep everything else the same.`;
      finalPrompt = finalPrompt ? `${mappingText} ${finalPrompt}` : mappingText;
    } else if (!finalPrompt && orderedImages.length > 0) {
      finalPrompt =
        "Replace the main character in the video with the character shown in the reference image(s). Keep everything else the same.";
    }

    if (!finalPrompt) {
      setErrorMsg("Please upload a replacement character image or enter a swap prompt.");
      return;
    }

    setErrorMsg("");
    setSwappingChar(true);
    setOutputResult(null);
    try {
      const formData = new FormData();
      formData.append("job_id", job.job_id);
      formData.append("prompt", finalPrompt);
      formData.append("aspect_ratio", swapAspectRatio);
      formData.append("resolution", swapResolution);
      formData.append("keep_original_audio", String(swapKeepAudio));
      formData.append("character_ids", JSON.stringify(orderedCharIds));
      orderedImages.slice(0, 6).forEach((img) => {
        formData.append("character_images", img);
      });

      const res = await fetch(apiUrl("/api/video/character-swap"), {
        method: "POST",
        headers: authHeaders(),
        body: formData,
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(data.detail || "Character swap failed");
      setOutputResult(data);
    } catch (err) {
      setErrorMsg(err.message);
    } finally {
      setSwappingChar(false);
    }
  };

  const filteredPresets =
    categoryFilter === "All"
      ? presets
      : presets.filter((p) => p.category === categoryFilter);

  const selectedPresetObj = presets.find((p) => p.id === selectedVoiceId);
  const selectedCustomObj = customVoices.find((v) => v.id === selectedVoiceId);
  const selectedFxObj = FX_PRESETS.find((f) => f.id === fxPreset);
  const selectedVoiceLabel =
    selectedVoiceId === "fx_effect"
      ? `FX: ${selectedFxObj?.name || "Custom"} (${fxPitch >= 0 ? "+" : ""}${fxPitch} st, ${fxTempo.toFixed(2)}x)`
      : selectedPresetObj?.name || selectedCustomObj?.display_name || selectedVoiceId;

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Header */}
      <header className="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
              <AudioLines className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-semibold text-lg tracking-tight leading-none">
                VoiceMorph Studio
              </h1>
              <p className="text-xs text-slate-400 mt-1">
                Video & Audio Voice Changer + Voice Cloning
              </p>
            </div>
          </div>

          <button
            onClick={() => setShowSettings((s) => !s)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-800/70 hover:bg-slate-800 text-sm transition cursor-pointer"
          >
            <KeyRound className="w-4 h-4 text-indigo-400" />
            <span className="text-emerald-300 font-medium">100% Free &amp; Unlimited</span>
            <Settings className="w-3.5 h-3.5 text-slate-400" />
          </button>
        </div>

        {showSettings && (
          <div className="border-t border-slate-800 bg-slate-900 px-4 sm:px-6 py-4">
            <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-start sm:items-center gap-3">
              <div className="flex-1 w-full">
                <label className="block text-xs font-medium text-slate-400 mb-1">
                  Backend API URL (for GitHub Pages / remote frontend)
                </label>
                <input
                  type="url"
                  value={backendUrl}
                  onChange={(e) => saveBackendUrl(e.target.value)}
                  placeholder="http://127.0.0.1:8000 or https://your-backend.onrender.com"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-indigo-500"
                />
              </div>
              <button
                onClick={() => setShowSettings(false)}
                className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-sm font-medium mt-4 sm:mt-5 cursor-pointer"
              >
                Done
              </button>
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 py-8 space-y-8">
        {errorMsg && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-200 text-sm flex items-center justify-between">
            <span>{errorMsg}</span>
            <button
              onClick={() => setErrorMsg("")}
              className="text-rose-300 hover:text-white text-xs underline ml-4 cursor-pointer"
            >
              Dismiss
            </button>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* LEFT COLUMN: Upload & Transcript */}
          <section className="lg:col-span-5 space-y-6">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-semibold text-base flex items-center gap-2">
                  <span className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-400 text-xs flex items-center justify-center font-bold">
                    1
                  </span>
                  Upload Video or Audio
                </h2>
                {job && (
                  <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 flex items-center gap-1">
                    {job.has_video ? (
                      <FileVideo className="w-3.5 h-3.5" />
                    ) : (
                      <FileAudio className="w-3.5 h-3.5" />
                    )}
                    {job.has_video ? "Video" : "Audio"}
                    {job.duration ? ` • ${job.duration.toFixed(1)}s` : ""}
                  </span>
                )}
              </div>

              <label className="block border-2 border-dashed border-slate-700 hover:border-indigo-500/70 rounded-xl p-6 text-center transition cursor-pointer bg-slate-950/50 overflow-hidden">
                <input
                  type="file"
                  accept="video/*,audio/*"
                  className="hidden"
                  onChange={(e) => handleMediaUpload(e.target.files?.[0])}
                />
                {uploading ? (
                  <div className="flex flex-col items-center gap-2 py-2">
                    <Loader2 className="w-8 h-8 text-indigo-400 animate-spin" />
                    <p className="text-sm text-slate-300">
                      Extracting audio & transcribing with Gemini...
                    </p>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-2">
                    <Upload className="w-8 h-8 text-slate-400" />
                    <p className="text-sm font-medium text-slate-200 truncate w-full px-2" title={job ? job.original_filename : ""}>
                      {job ? job.original_filename : "Click to upload Video or Audio"}
                    </p>
                    <p className="text-xs text-slate-500">
                      MP4, MOV, WebM, MP3, WAV, M4A supported
                    </p>
                  </div>
                )}
              </label>

              {job && (
                <div className="space-y-3 pt-2">
                  <div className="text-xs font-medium text-slate-400 uppercase tracking-wider">
                    Original Preview
                  </div>
                  {job.has_video ? (
                    <>
                      <video
                        src={apiUrl(job.original_url)}
                        controls
                        className="w-full rounded-xl bg-black max-h-56"
                      />
                      <div className="p-3 rounded-xl bg-slate-950/70 border border-slate-800 space-y-2">
                        <div className="text-xs font-medium text-slate-300">
                          Quick Upscale Video (Keep Original Audio — No Voice Change)
                        </div>
                        <div className="flex flex-wrap items-center gap-2">
                          {[
                            { id: "720p", label: "720p HD" },
                            { id: "1080p", label: "1080p FHD" },
                            { id: "4k", label: "4K UHD" },
                          ].map((opt) => (
                            <button
                              key={opt.id}
                              type="button"
                              onClick={() => setVideoResolution(opt.id)}
                              className={`px-2.5 py-1.5 rounded-lg border text-xs font-medium transition cursor-pointer ${
                                videoResolution === opt.id
                                  ? "border-emerald-500 bg-emerald-500/15 text-emerald-200"
                                  : "border-slate-700 bg-slate-900 text-slate-300 hover:border-slate-600"
                              }`}
                            >
                              {opt.label}
                            </button>
                          ))}
                          <button
                            type="button"
                            onClick={handleUpscaleOnly}
                            disabled={upscalingOnly}
                            className="ml-auto px-3.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-xs font-medium text-white flex items-center gap-1.5 cursor-pointer"
                          >
                            {upscalingOnly ? (
                              <>
                                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                                Upscaling...
                              </>
                            ) : (
                              <>
                                <Sparkles className="w-3.5 h-3.5" />
                                Upscale ({videoResolution === "original" ? "1080p" : videoResolution})
                              </>
                            )}
                          </button>
                        </div>
                      </div>
                    </>
                  ) : (
                    <audio src={apiUrl(job.original_url)} controls className="w-full" />
                  )}

                  <div>
                    <label className="block text-xs font-medium text-slate-400 mb-1.5">
                      Detected Speech Transcript (editable)
                    </label>
                    <textarea
                      rows={4}
                      value={transcript}
                      onChange={(e) => setTranscript(e.target.value)}
                      placeholder="Transcribed speech will appear here..."
                      className="w-full rounded-xl bg-slate-950 border border-slate-700 p-3 text-sm text-slate-100 focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                </div>
              )}
            </div>

            {/* Step 3: Output Result */}
            {outputResult && (
              <div className="rounded-2xl border border-emerald-500/30 bg-emerald-950/10 p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold text-base text-emerald-300 flex items-center gap-2">
                    <Sparkles className="w-5 h-5" />
                    Transformed Output
                  </h2>
                  <a
                    href={apiUrl(outputResult.output_url)}
                    download={outputResult.output_filename}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-medium text-white transition"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Download
                  </a>
                </div>

                {outputResult.has_video ? (
                  <video
                    src={apiUrl(outputResult.output_url)}
                    controls
                    autoPlay
                    className="w-full rounded-xl bg-black max-h-64"
                  />
                ) : (
                  <audio src={apiUrl(outputResult.output_url)} controls autoPlay className="w-full" />
                )}
              </div>
            )}
          </section>

          {/* RIGHT COLUMN: Target Voice Selection */}
          <section className="lg:col-span-7 rounded-2xl border border-slate-800 bg-slate-900/50 p-5 flex flex-col justify-between space-y-5">
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-semibold text-base flex items-center gap-2">
                  <span className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-400 text-xs flex items-center justify-center font-bold">
                    2
                  </span>
                  Choose Target Voice
                </h2>

                <div className="flex rounded-xl bg-slate-950 p-1 border border-slate-800 text-xs font-medium">
                  <button
                    onClick={() => setVoiceTab("presets")}
                    className={`px-3 py-1.5 rounded-lg transition cursor-pointer ${
                      voiceTab === "presets"
                        ? "bg-indigo-600 text-white"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    Voice Presets
                  </button>
                  <button
                    onClick={() => {
                      setVoiceTab("effects");
                      setSelectedVoiceId("fx_effect");
                    }}
                    className={`px-3 py-1.5 rounded-lg transition cursor-pointer ${
                      voiceTab === "effects"
                        ? "bg-indigo-600 text-white"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    Voice Effects (Fast)
                  </button>
                  <button
                    onClick={() => setVoiceTab("clone")}
                    className={`px-3 py-1.5 rounded-lg transition cursor-pointer ${
                      voiceTab === "clone"
                        ? "bg-indigo-600 text-white"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    Clone Uploaded Voice
                  </button>
                  <button
                    onClick={() => setVoiceTab("charswap")}
                    className={`px-3 py-1.5 rounded-lg transition cursor-pointer ${
                      voiceTab === "charswap"
                        ? "bg-violet-600 text-white"
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    Video Character Swap
                  </button>
                </div>
              </div>

              {/* TAB 1: PRESETS */}
              {voiceTab === "presets" && (
                <div className="space-y-4">
                  <div className="flex items-center gap-2 flex-wrap">
                    {["All", "Tamil", "Male", "Female", "Character"].map((cat) => (
                      <button
                        key={cat}
                        onClick={() => setCategoryFilter(cat)}
                        className={`px-3 py-1 rounded-full text-xs font-medium border transition cursor-pointer ${
                          categoryFilter === cat
                            ? "bg-indigo-500/20 border-indigo-500 text-indigo-300"
                            : "bg-slate-950 border-slate-800 text-slate-400 hover:border-slate-700"
                        }`}
                      >
                        {cat}
                      </button>
                    ))}
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 max-h-72 overflow-y-auto pr-1">
                    {filteredPresets.map((preset) => {
                      const active = selectedVoiceId === preset.id;
                      const isPlaying = previewingId === preset.id;
                      const isLoading = loadingPreviewId === preset.id;
                      return (
                        <div
                          key={preset.id}
                          onClick={() => setSelectedVoiceId(preset.id)}
                          className={`text-left p-3.5 rounded-xl border transition cursor-pointer flex items-start justify-between gap-2 ${
                            active
                              ? "border-indigo-500 bg-indigo-500/10"
                              : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                          }`}
                        >
                          <div className="min-w-0">
                            <div className="flex items-center gap-2">
                              <span className="font-medium text-sm text-slate-100 truncate">
                                {preset.name}
                              </span>
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400 shrink-0">
                                {preset.category}
                              </span>
                            </div>
                            <p className="text-xs text-slate-400 mt-1 line-clamp-2">
                              {preset.description}
                            </p>
                          </div>
                          <div className="flex items-center gap-1.5 shrink-0">
                            <button
                              type="button"
                              onClick={(e) => handlePreviewVoice(e, preset.id)}
                              title={isPlaying ? "Stop preview" : "Preview voice"}
                              className={`p-1.5 rounded-lg border transition cursor-pointer ${
                                isPlaying
                                  ? "border-indigo-400 bg-indigo-500/20 text-indigo-300"
                                  : "border-slate-700 bg-slate-900 hover:border-indigo-500 text-slate-300"
                              }`}
                            >
                              {isLoading ? (
                                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                              ) : isPlaying ? (
                                <Square className="w-3.5 h-3.5" />
                              ) : (
                                <Play className="w-3.5 h-3.5" />
                              )}
                            </button>
                            {active && <Check className="w-4 h-4 text-indigo-400" />}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* TAB 1.5: INSTANT VOICE EFFECTS */}
              {voiceTab === "effects" && (
                <div className="space-y-4">
                  <div className="p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs text-indigo-200">
                    Applies instant FFmpeg pitch, speed, tremolo, and transformer effects directly to
                    your uploaded video or audio (~1 second, keeps your exact original voice &amp;
                    timing).
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    {FX_PRESETS.map((fx) => {
                      const active = selectedVoiceId === "fx_effect" && fxPreset === fx.id;
                      return (
                        <button
                          key={fx.id}
                          type="button"
                          onClick={() => {
                            setSelectedVoiceId("fx_effect");
                            setFxPreset(fx.id);
                            setFxPitch(fx.pitch);
                            setFxTempo(fx.tempo);
                          }}
                          className={`text-left p-3 rounded-xl border transition cursor-pointer flex items-start justify-between gap-2 ${
                            active
                              ? "border-indigo-500 bg-indigo-500/10"
                              : "border-slate-800 bg-slate-950/60 hover:border-slate-700"
                          }`}
                        >
                          <div>
                            <div className="font-medium text-sm text-slate-100">{fx.name}</div>
                            <div className="text-xs text-slate-400 mt-0.5">{fx.desc}</div>
                          </div>
                          {active && <Check className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />}
                        </button>
                      );
                    })}
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                    <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-1.5">
                      <div className="flex justify-between text-xs">
                        <span className="text-slate-400">Pitch Shift</span>
                        <span className="font-medium text-indigo-300">
                          {fxPitch > 0 ? `+${fxPitch}` : fxPitch} semitones
                        </span>
                      </div>
                      <input
                        type="range"
                        min={-12}
                        max={12}
                        step={0.5}
                        value={fxPitch}
                        onChange={(e) => {
                          setSelectedVoiceId("fx_effect");
                          setFxPitch( parseFloat(e.target.value) );
                        }}
                        className="w-full accent-indigo-500 cursor-pointer"
                      />
                    </div>
                    <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-1.5">
                      <div className="flex justify-between text-xs">
                        <span className="text-slate-400">Speed / Tempo</span>
                        <span className="font-medium text-indigo-300">{fxTempo.toFixed(2)}x</span>
                      </div>
                      <input
                        type="range"
                        min={0.7}
                        max={1.5}
                        step={0.05}
                        value={fxTempo}
                        onChange={(e) => {
                          setSelectedVoiceId("fx_effect");
                          setFxTempo(parseFloat(e.target.value));
                        }}
                        className="w-full accent-indigo-500 cursor-pointer"
                      />
                    </div>
                  </div>
                </div>
              )}

              {/* TAB 2: CLONE UPLOADED VOICE */}
              {voiceTab === "clone" && (
                <form onSubmit={handleCloneVoice} className="space-y-4">
                  <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-200 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="font-medium flex items-center gap-1.5">
                        <UserCheck className="w-4 h-4 text-emerald-400" />
                        Exact Local Voice Clone (OpenVoice v2 — 100% Free, Any Language)
                      </p>
                    </div>
                    <p className="text-emerald-200/80">
                      Upload any audio or video containing the exact voice you want (e.g., Tamil,
                      English, Hindi). Your PC extracts the speaker&apos;s exact vocal timbre
                      locally—no Paid Tier or consent clip needed.
                    </p>
                  </div>

                  {cloneProfileNote && (
                    <div className="p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/30 text-xs text-indigo-200">
                      {cloneProfileNote}
                    </div>
                  )}

                  <div>
                    <label className="block text-xs font-medium text-slate-400 mb-1">
                      Voice Name
                    </label>
                    <input
                      type="text"
                      value={cloneName}
                      onChange={(e) => setCloneName(e.target.value)}
                      placeholder="e.g., My Custom Voice"
                      className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-indigo-500"
                    />
                  </div>

                  <div className={`grid grid-cols-1 ${cloneMode === "paid" ? "sm:grid-cols-2" : ""} gap-3`}>
                    <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-950/60 space-y-2">
                      <label className="block text-xs font-medium text-slate-300">
                        Reference Voice Sample (Audio or Video)
                      </label>
                      <label className="flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg border border-dashed border-slate-700 hover:border-indigo-500 text-xs text-slate-300 cursor-pointer">
                        <Upload className="w-4 h-4 text-slate-400" />
                        <span className="truncate">
                          {sourceFile ? sourceFile.name : "Upload audio or video"}
                        </span>
                        <input
                          type="file"
                          accept="audio/*,video/*"
                          className="hidden"
                          onChange={(e) => setSourceFile(e.target.files?.[0] || null)}
                        />
                      </label>
                    </div>

                    {cloneMode === "paid" && (
                      <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-950/60 space-y-2">
                        <label className="block text-xs font-medium text-slate-300">
                          2. Speaker Consent Recording
                        </label>
                        <div className="flex gap-2">
                          {!recording ? (
                            <button
                              type="button"
                              onClick={startRecordingConsent}
                              className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-rose-600/20 hover:bg-rose-600/30 border border-rose-500/40 text-rose-200 text-xs font-medium cursor-pointer"
                            >
                              <Mic className="w-3.5 h-3.5" />
                              Record Mic
                            </button>
                          ) : (
                            <button
                              type="button"
                              onClick={stopRecordingConsent}
                              className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-rose-600 text-white text-xs font-medium animate-pulse cursor-pointer"
                            >
                              <Square className="w-3.5 h-3.5" />
                              Stop ({recordSeconds}s)
                            </button>
                          )}
                          <label className="px-3 py-2 rounded-lg border border-slate-700 hover:border-slate-500 text-xs text-slate-300 cursor-pointer flex items-center">
                            File
                            <input
                              type="file"
                              accept="audio/*,video/*"
                              className="hidden"
                              onChange={(e) => {
                                const f = e.target.files?.[0] || null;
                                setConsentFile(f);
                                if (f) setConsentBlobUrl(URL.createObjectURL(f));
                              }}
                            />
                          </label>
                        </div>
                        {consentBlobUrl && (
                          <audio src={consentBlobUrl} controls className="w-full h-8 mt-1" />
                        )}
                      </div>
                    )}
                  </div>

                  {cloneMode === "paid" && consentStatement && (
                    <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-xs text-slate-400">
                      <span className="text-slate-500 font-medium">Read aloud for consent: </span>
                      <span className="italic text-slate-200">"{consentStatement}"</span>
                    </div>
                  )}

                  <button
                    type="submit"
                    disabled={cloning}
                    className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-sm font-medium flex items-center justify-center gap-2 cursor-pointer"
                  >
                    {cloning ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Analyzing & Creating Voice...
                      </>
                    ) : (
                      <>
                        <Plus className="w-4 h-4" />
                        Create & Select Cloned Voice
                      </>
                    )}
                  </button>
                </form>
              )}

              {/* TAB 3: DESIGN VOICE */}
              {voiceTab === "design" && (
                <form onSubmit={handleDesignVoice} className="space-y-4">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">
                        Persona Name
                      </label>
                      <input
                        type="text"
                        value={designName}
                        onChange={(e) => setDesignName(e.target.value)}
                        placeholder="e.g., Space Explorer"
                        className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-indigo-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">
                        Gender
                      </label>
                      <select
                        value={designGender}
                        onChange={(e) => setDesignGender(e.target.value)}
                        className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-indigo-500"
                      >
                        <option value="neutral">Neutral</option>
                        <option value="male">Male</option>
                        <option value="female">Female</option>
                      </select>
                    </div>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-400 mb-1">
                      Voice Description
                    </label>
                    <textarea
                      rows={3}
                      value={designPrompt}
                      onChange={(e) => setDesignPrompt(e.target.value)}
                      placeholder="e.g., A warm, thoughtful astronomer in his late 60s with a gentle British accent, speaking with quiet wonder."
                      className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-indigo-500"
                    />
                  </div>
                  <button
                    type="submit"
                    disabled={designing}
                    className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-sm font-medium flex items-center justify-center gap-2 cursor-pointer"
                  >
                    {designing ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Designing Voice...
                      </>
                    ) : (
                      <>
                        <Wand2 className="w-4 h-4" />
                        Create Designed Voice
                      </>
                    )}
                  </button>
                </form>
              )}

              {/* TAB 4: VIDEO CHARACTER SWAP */}
              {voiceTab === "charswap" && (
                <form onSubmit={handleCharacterSwap} className="space-y-4">
                  <div className="p-3 rounded-xl bg-violet-500/10 border border-violet-500/20 text-xs text-violet-200 flex flex-wrap items-center justify-between gap-2">
                    <span>
                      <strong>1.</strong> Analyze video characters &rarr; <strong>2.</strong> Upload
                      replacement image for each character &rarr; <strong>3.</strong> Submit.
                    </span>
                    <button
                      type="button"
                      onClick={handleAnalyzeCharacters}
                      disabled={analyzingChars || !job?.has_video}
                      className="px-3 py-1.5 rounded-lg bg-violet-600 hover:bg-violet-500 disabled:opacity-50 text-xs font-medium text-white flex items-center gap-1.5 cursor-pointer"
                    >
                      {analyzingChars ? (
                        <>
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          Analyzing Video...
                        </>
                      ) : (
                        <>
                          <Wand2 className="w-3.5 h-3.5" />
                          Analyze Video Characters
                        </>
                      )}
                    </button>
                  </div>

                  {/* Detected Characters Mapping List */}
                  {detectedCharacters.length > 0 && (
                    <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 space-y-3">
                      {detectedFrameUrl && (
                        <div className="flex items-center gap-3 pb-2 border-b border-slate-800">
                          <img
                            src={apiUrl(detectedFrameUrl)}
                            alt="Video frame"
                            className="w-16 h-16 rounded-lg object-cover border border-slate-700"
                          />
                          <div className="text-xs text-slate-400">
                            <div className="font-medium text-slate-200">
                              Detected {detectedCharacters.length} Character
                              {detectedCharacters.length > 1 ? "s" : ""}
                            </div>
                            <div>Click + next to any character to upload its replacement image.</div>
                          </div>
                        </div>
                      )}

                      <div className="space-y-2.5">
                        {detectedCharacters.map((char) => {
                          const repFile = charReplacements[char.id];
                          return (
                            <div
                              key={char.id}
                              className="flex items-center justify-between gap-3 p-2.5 rounded-xl bg-slate-900/70 border border-slate-800"
                            >
                              <div className="flex items-center gap-3 min-w-0">
                                <img
                                  src={apiUrl(char.thumbnail_url)}
                                  alt={char.label}
                                  className="w-14 h-14 rounded-xl object-cover border border-slate-700 shrink-0"
                                />
                                <span className="text-xs font-medium text-slate-200 truncate">
                                  {char.label}
                                </span>
                              </div>

                              <span className="text-slate-400 text-lg font-semibold shrink-0">
                                &rsaquo;
                              </span>

                              {repFile ? (
                                <div className="relative shrink-0">
                                  <img
                                    src={URL.createObjectURL(repFile)}
                                    alt={repFile.name}
                                    className="w-14 h-14 rounded-xl object-cover border border-violet-500"
                                  />
                                  <button
                                    type="button"
                                    onClick={() =>
                                      setCharReplacements((prev) => {
                                        const next = { ...prev };
                                        delete next[char.id];
                                        return next;
                                      })
                                    }
                                    title="Remove replacement"
                                    className="absolute -top-1.5 -right-1.5 w-5 h-5 rounded-full bg-rose-600 text-white flex items-center justify-center text-xs cursor-pointer"
                                  >
                                    &times;
                                  </button>
                                </div>
                              ) : (
                                <label
                                  title="Upload replacement character image"
                                  className="w-14 h-14 rounded-xl border border-dashed border-slate-600 hover:border-violet-500 bg-slate-950 flex items-center justify-center text-slate-300 hover:text-violet-300 cursor-pointer shrink-0 transition"
                                >
                                  <Plus className="w-5 h-5" />
                                  <input
                                    type="file"
                                    accept="image/*"
                                    className="hidden"
                                    onChange={(e) => {
                                      const f = e.target.files?.[0];
                                      if (!f) return;
                                      setCharReplacements((prev) => ({ ...prev, [char.id]: f }));
                                      e.target.value = "";
                                    }}
                                  />
                                </label>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  <div>
                    <label className="block text-xs font-medium text-slate-400 mb-1">
                      Character Swap Prompt <span className="text-slate-500">(optional)</span>
                    </label>
                    <textarea
                      rows={3}
                      value={swapPrompt}
                      onChange={(e) => setSwapPrompt(e.target.value)}
                      placeholder="e.g., Replace the monkey with a cute cartoon panda wearing sunglasses. Keep everything else the same."
                      className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-violet-500"
                    />
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      {[
                        "Replace the character with the character from the reference image. Keep everything else the same.",
                        "Replace the monkey with a cute 3D Pixar-style tiger wearing a lungi. Keep everything else the same.",
                        "Transform the video into Japanese anime style while keeping the exact motion and expressions.",
                      ].map((ex) => (
                        <button
                          key={ex}
                          type="button"
                          onClick={() => setSwapPrompt(ex)}
                          className="text-[11px] px-2.5 py-1 rounded-full bg-slate-800/80 hover:bg-slate-700 text-slate-300 transition cursor-pointer text-left"
                        >
                          {ex.slice(0, 52)}...
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-950/60 space-y-2.5">
                    <div className="flex items-center justify-between">
                      <label className="block text-xs font-medium text-slate-300">
                        Reference Character Images (Optional, up to 6)
                      </label>
                      {swapCharImages.length > 0 && (
                        <button
                          type="button"
                          onClick={() => setSwapCharImages([])}
                          className="text-[11px] text-rose-400 hover:text-rose-300 cursor-pointer"
                        >
                          Clear all ({swapCharImages.length}/6)
                        </button>
                      )}
                    </div>
                    <label className="flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg border border-dashed border-slate-700 hover:border-violet-500 text-xs text-slate-300 cursor-pointer">
                      <Upload className="w-4 h-4 text-slate-400" />
                      <span>
                        {swapCharImages.length > 0
                          ? `Add more images (${swapCharImages.length}/6 selected)`
                          : "Upload 1–6 character/prop/background images (PNG / JPG)"}
                      </span>
                      <input
                        type="file"
                        accept="image/*"
                        multiple
                        className="hidden"
                        onChange={(e) => {
                          const files = Array.from(e.target.files || []);
                          if (files.length === 0) return;
                          setSwapCharImages((prev) => [...prev, ...files].slice(0, 6));
                          e.target.value = "";
                        }}
                      />
                    </label>
                    {swapCharImages.length > 0 && (
                      <div className="flex flex-wrap gap-2 pt-1">
                        {swapCharImages.map((img, idx) => (
                          <div
                            key={`${img.name}-${idx}`}
                            className="relative group flex items-center gap-2 px-2 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-slate-200"
                          >
                            <img
                              src={URL.createObjectURL(img)}
                              alt={img.name}
                              className="w-7 h-7 rounded object-cover"
                            />
                            <span className="max-w-[110px] truncate">{img.name}</span>
                            <button
                              type="button"
                              onClick={() =>
                                setSwapCharImages((prev) => prev.filter((_, i) => i !== idx))
                              }
                              className="text-slate-400 hover:text-rose-400 cursor-pointer"
                              title="Remove image"
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                    <div>
                      <label className="block text-slate-400 mb-1">Aspect Ratio</label>
                      <select
                        value={swapAspectRatio}
                        onChange={(e) => setSwapAspectRatio(e.target.value)}
                        className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-200"
                      >
                        <option value="9:16">9:16 (Portrait / Reels)</option>
                        <option value="16:9">16:9 (Landscape)</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-slate-400 mb-1">Output Resolution</label>
                      <select
                        value={swapResolution}
                        onChange={(e) => setSwapResolution(e.target.value)}
                        className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-200"
                      >
                        <option value="720p">720p HD</option>
                        <option value="1080p">1080p Full HD</option>
                        <option value="4k">4K UHD</option>
                      </select>
                    </div>
                    <label className="flex items-center gap-2 pt-5 text-slate-300 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={swapKeepAudio}
                        onChange={(e) => setSwapKeepAudio(e.target.checked)}
                        className="accent-violet-500"
                      />
                      Keep original audio
                    </label>
                  </div>

                  <button
                    type="submit"
                    disabled={swappingChar || !job?.has_video}
                    className="w-full py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 hover:from-violet-500 hover:to-fuchsia-500 disabled:opacity-50 text-sm font-medium text-white flex items-center justify-center gap-2 cursor-pointer"
                  >
                    {swappingChar ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        Swapping Characters Locally...
                      </>
                    ) : (
                      <>
                        <Sparkles className="w-4 h-4" />
                        Swap Video Character
                      </>
                    )}
                  </button>
                </form>
              )}

              {/* Saved Custom Voices List */}
              {customVoices.length > 0 && (
                <div className="pt-2 border-t border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">
                      Your Cloned & Designed Voices
                    </span>
                    <button
                      type="button"
                      onClick={fetchCustomVoices}
                      className="text-xs text-slate-400 hover:text-slate-200 flex items-center gap-1 cursor-pointer"
                    >
                      <RefreshCw className={`w-3 h-3 ${loadingCustom ? "animate-spin" : ""}`} />
                      Refresh
                    </button>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {customVoices.map((v) => {
                      const active = selectedVoiceId === v.id;
                      const isPlaying = previewingId === v.id;
                      const isLoading = loadingPreviewId === v.id;
                      return (
                        <div
                          key={v.id}
                          className={`flex items-center gap-2 px-3 py-1.5 rounded-lg border text-xs transition ${
                            active
                              ? "border-indigo-500 bg-indigo-500/15 text-indigo-200"
                              : "border-slate-800 bg-slate-950 text-slate-300"
                          }`}
                        >
                          <button
                            type="button"
                            onClick={(e) => handlePreviewVoice(e, v.id)}
                            title={isPlaying ? "Stop preview" : "Preview voice"}
                            className="text-indigo-400 hover:text-indigo-300 cursor-pointer"
                          >
                            {isLoading ? (
                              <Loader2 className="w-3.5 h-3.5 animate-spin" />
                            ) : isPlaying ? (
                              <Square className="w-3.5 h-3.5" />
                            ) : (
                              <Play className="w-3.5 h-3.5" />
                            )}
                          </button>
                          <button
                            type="button"
                            onClick={() => setSelectedVoiceId(v.id)}
                            className="font-medium cursor-pointer"
                          >
                            {v.display_name}{" "}
                            <span className="text-[10px] text-slate-500">({v.type})</span>
                          </button>
                          <button
                            type="button"
                            onClick={() => handleDeleteVoice(v.id)}
                            title="Delete voice"
                            className="text-slate-500 hover:text-rose-400 cursor-pointer"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Local Voice Conversion Mode Toggle */}
              {selectedVoiceId.startsWith("local_") && (
                <div className="p-3.5 rounded-xl bg-indigo-500/10 border border-indigo-500/30 space-y-2">
                  <div className="text-xs font-medium text-indigo-200">
                    Exact Cloned Voice Conversion Mode
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                    <button
                      type="button"
                      onClick={() => setDirectTransfer(true)}
                      className={`p-2.5 rounded-lg border text-left transition cursor-pointer ${
                        directTransfer
                          ? "border-indigo-500 bg-indigo-600/20 text-white"
                          : "border-slate-800 bg-slate-950/60 text-slate-400"
                      }`}
                    >
                      <div className="font-medium">Direct Voice Transfer</div>
                      <div className="text-[11px] opacity-80 mt-0.5">
                        Keeps original video timing, emotion &amp; pauses
                      </div>
                    </button>
                    <button
                      type="button"
                      onClick={() => setDirectTransfer(false)}
                      className={`p-2.5 rounded-lg border text-left transition cursor-pointer ${
                        !directTransfer
                          ? "border-indigo-500 bg-indigo-600/20 text-white"
                          : "border-slate-800 bg-slate-950/60 text-slate-400"
                      }`}
                    >
                      <div className="font-medium">Re-speak Transcript (TTS)</div>
                      <div className="text-[11px] opacity-80 mt-0.5">
                        Speaks edited transcript text in cloned voice
                      </div>
                    </button>
                  </div>
                </div>
              )}

              {/* Delivery Style & Model */}
              <div className="pt-3 border-t border-slate-800 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label className="text-xs font-medium text-slate-400">
                    Speaking Style (optional override)
                  </label>
                  <select
                    value={ttsModel}
                    onChange={(e) => setTtsModel(e.target.value)}
                    className="text-xs px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-700 text-slate-300"
                  >
                    <option value="gemini-3.8-flash-tts">Gemini 3.8 Flash TTS (Best Quality)</option>
                    <option value="gemini-3.8-flash-lite-tts">
                      Gemini 3.8 Flash-Lite TTS (Faster)
                    </option>
                  </select>
                </div>
                <input
                  type="text"
                  value={styleInput}
                  onChange={(e) => setStyleInput(e.target.value)}
                  placeholder="Leave blank for preset default, or e.g. 'excited and fast-paced'"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-indigo-500"
                />
                <div className="flex flex-wrap gap-1.5">
                  {STYLE_CHIPS.map((chip) => (
                    <button
                      key={chip}
                      type="button"
                      onClick={() => setStyleInput(chip)}
                      className="text-[11px] px-2.5 py-1 rounded-full bg-slate-800/80 hover:bg-slate-700 text-slate-300 transition cursor-pointer"
                    >
                      {chip}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Custom Text Voice Preview */}
            <div className="pt-3 border-t border-slate-800 space-y-2.5">
              <label className="block text-xs font-medium text-slate-400">
                Type Text &amp; Preview Selected Voice ({selectedVoiceLabel})
              </label>
              <div className="flex flex-col sm:flex-row gap-2">
                <input
                  type="text"
                  value={customPreviewText}
                  onChange={(e) => setCustomPreviewText(e.target.value)}
                  placeholder="Type anything in Tamil, English, etc. to hear this voice..."
                  className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-sm focus:outline-none focus:border-indigo-500"
                />
                <button
                  type="button"
                  onClick={handleCustomTextPreview}
                  disabled={generatingTextPreview}
                  className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 disabled:opacity-50 text-xs font-medium text-slate-100 flex items-center justify-center gap-1.5 shrink-0 cursor-pointer"
                >
                  {generatingTextPreview ? (
                    <>
                      <Loader2 className="w-3.5 h-3.5 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <Play className="w-3.5 h-3.5 text-indigo-400" />
                      Preview Voice
                    </>
                  )}
                </button>
              </div>
              {customPreviewUrl && (
                <audio src={customPreviewUrl} controls autoPlay className="w-full h-9" />
              )}
            </div>

            {/* Video Output Resolution (Upscale) */}
            {job?.has_video && (
              <div className="pt-3 border-t border-slate-800 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <label className="text-xs font-medium text-slate-400">
                    Video Output Resolution (Upscale)
                  </label>
                  <button
                    type="button"
                    onClick={handleUpscaleOnly}
                    disabled={upscalingOnly || videoResolution === "original"}
                    className="text-xs text-indigo-400 hover:text-indigo-300 disabled:opacity-40 underline cursor-pointer"
                  >
                    {upscalingOnly ? "Upscaling..." : "Upscale Video Only (Keep Original Audio)"}
                  </button>
                </div>
                <div className="grid grid-cols-4 gap-2 text-xs">
                  {[
                    { id: "original", label: "Original" },
                    { id: "720p", label: "720p HD" },
                    { id: "1080p", label: "1080p FHD" },
                    { id: "4k", label: "4K UHD" },
                  ].map((opt) => (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => setVideoResolution(opt.id)}
                      className={`py-2 px-2 rounded-lg border font-medium transition cursor-pointer ${
                        videoResolution === opt.id
                          ? "border-indigo-500 bg-indigo-500/15 text-indigo-200"
                          : "border-slate-800 bg-slate-950/60 text-slate-400 hover:border-slate-700"
                      }`}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Action Button */}
            <div className="pt-4 border-t border-slate-800 flex flex-col sm:flex-row items-center justify-between gap-4">
              <div className="text-xs text-slate-400 flex items-center gap-2">
                <Volume2 className="w-4 h-4 text-indigo-400" />
                <span>
                  Selected Voice: <strong className="text-slate-200">{selectedVoiceLabel}</strong>
                </span>
              </div>

              <button
                onClick={handleConvert}
                disabled={converting || !job}
                className="w-full sm:w-auto px-6 py-3 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-50 font-semibold text-sm text-white shadow-lg shadow-indigo-500/20 flex items-center justify-center gap-2 transition cursor-pointer"
              >
                {converting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Transforming Voice...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" />
                    Transform Voice
                  </>
                )}
              </button>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
