import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft, ArrowRight, Camera, Check, Clock3, Maximize2, Mic, MicOff,
  Minimize2, Pause, Send, SkipForward, UserRound, Volume2,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { api, errorMessage } from "../services/api";
import { Feedback, Interview } from "../types";

type InterviewDetail = Interview & {
  current_question: number;
  current_prompt: string | null;
  question_number: number;
  total_questions: number;
  questions: string[];
  answers: Array<{ question: string; answer: string; score: number; skipped: boolean; is_followup: boolean }>;
};
type StepResult = {
  status: string;
  question?: string;
  question_number?: number;
  total_questions: number;
  feedback?: Feedback | null;
};
type ChatMessage = { role: "interviewer" | "candidate"; text: string };
export default function InterviewRoom({ id, onComplete }: { id: number; onComplete: () => void }) {
  const [detail, setDetail] = useState<InterviewDetail | null>(null);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [questionNumber, setQuestionNumber] = useState(1);
  const [totalQuestions, setTotalQuestions] = useState(8);
  const [answer, setAnswer] = useState("");
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [liveTranscribing, setLiveTranscribing] = useState(false);
  const [liveTranscriptStatus, setLiveTranscriptStatus] = useState("");
  const [mediaReady, setMediaReady] = useState(false);
  const [audioInputs, setAudioInputs] = useState<MediaDeviceInfo[]>([]);
  const [selectedAudioInput, setSelectedAudioInput] = useState("");
  const [microphoneLevel, setMicrophoneLevel] = useState(0);
  const [switchingAudioInput, setSwitchingAudioInput] = useState(false);
  const [voiceTranscriptReady, setVoiceTranscriptReady] = useState(false);
  const [roomFullscreen, setRoomFullscreen] = useState(false);
  const [seconds, setSeconds] = useState(30 * 60);
  const [elapsed, setElapsed] = useState(0);
  const videoRef = useRef<HTMLVideoElement>(null);
  const interviewPageRef = useRef<HTMLElement>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const mediaStream = useRef<MediaStream | null>(null);
  const microphoneAudioContext = useRef<AudioContext | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const recordingChunks = useRef<Blob[]>([]);
  const recordingBaseAnswer = useRef("");
  const liveTranscriptRecognized = useRef(false);
  const partialTimer = useRef<number | null>(null);
  const lastSpokenQuestion = useRef("");
  const speechRequestId = useRef(0);
  const timeLimitReached = useRef(false);

  useEffect(() => {
    let active = true;
    api.get<InterviewDetail>(`/interviews/${id}`).then(async ({ data }) => {
      if (!active) return;
      setDetail(data);
      setChatMessages(data.answers.flatMap((item) => [
        { role: "interviewer" as const, text: item.question },
        {
          role: "candidate" as const,
          text: item.skipped ? "I chose to skip this question." : item.answer,
        },
      ]));
      if (data.status === "completed") { onComplete(); return; }
      if (data.status === "draft") {
        const { data: started } = await api.post<StepResult>(`/interviews/${id}/start`);
        if (active && started.question) {
          setQuestion(started.question);
          setQuestionNumber(started.question_number ?? 1);
          setTotalQuestions(started.total_questions);
        }
      } else {
        setQuestion(data.current_prompt ?? data.questions[data.current_question] ?? "");
        setQuestionNumber(data.question_number);
        setTotalQuestions(data.total_questions);
      }
    }).catch((reason) => { if (active) setError(errorMessage(reason)); });
    return () => { active = false; stopDevices(); window.speechSynthesis?.cancel(); };
  }, [id]);

  useEffect(() => {
    if (detail?.mode === "chat") {
      chatEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  }, [chatMessages, detail?.mode, question, busy]);

  useEffect(() => {
    if (!detail) return;
    if (detail?.mode === "video" && !mediaReady) return;
    const timer = window.setInterval(() => {
      setElapsed((value) => value + 1);
      setSeconds((value) => Math.max(0, value - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [detail?.mode, mediaReady]);

  useEffect(() => {
    if (detail) setSeconds(detail.duration_minutes * 60);
  }, [detail?.id, detail?.duration_minutes]);

  useEffect(() => {
    if (seconds !== 0 || !detail || detail.status === "completed" || timeLimitReached.current) return;
    timeLimitReached.current = true;
    void finishAtTimeLimit();
  }, [seconds, detail?.status]);

  useEffect(() => {
    if (videoRef.current && mediaStream.current) videoRef.current.srcObject = mediaStream.current;
  }, [mediaReady]);

  useEffect(() => {
    if (!mediaReady) return;
    let active = true;
    const updateInputs = async () => {
      try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        if (!active) return;
        const inputs = devices.filter((device) => device.kind === "audioinput");
        setAudioInputs(inputs);
        const activeInput = mediaStream.current?.getAudioTracks()[0]?.getSettings().deviceId;
        setSelectedAudioInput(activeInput || inputs[0]?.deviceId || "");
      } catch {
        if (active) setError("Could not list microphones. The current microphone remains active.");
      }
    };
    void updateInputs();
    navigator.mediaDevices.addEventListener("devicechange", updateInputs);
    return () => {
      active = false;
      navigator.mediaDevices.removeEventListener("devicechange", updateInputs);
    };
  }, [mediaReady]);

  useEffect(() => {
    const track = mediaReady ? mediaStream.current?.getAudioTracks()[0] : undefined;
    if (!track || typeof AudioContext === "undefined") {
      setMicrophoneLevel(0);
      return;
    }
    const context = new AudioContext();
    const analyser = context.createAnalyser();
    analyser.fftSize = 512;
    const source = context.createMediaStreamSource(new MediaStream([track]));
    const samples = new Uint8Array(analyser.fftSize);
    source.connect(analyser);
    microphoneAudioContext.current = context;
    const levelTimer = window.setInterval(() => {
      analyser.getByteTimeDomainData(samples);
      let sumSquares = 0;
      for (const sample of samples) {
        const amplitude = (sample - 128) / 128;
        sumSquares += amplitude * amplitude;
      }
      const rms = Math.sqrt(sumSquares / samples.length);
      setMicrophoneLevel(Math.min(100, Math.round(rms * 1000)));
    }, 100);
    void context.resume().catch(() => {
      setError("The microphone level indicator could not start. Recording is still available.");
    });
    return () => {
      window.clearInterval(levelTimer);
      source.disconnect();
      if (microphoneAudioContext.current === context) microphoneAudioContext.current = null;
      void context.close();
    };
  }, [mediaReady, selectedAudioInput]);

  useEffect(() => {
    const syncFullscreen = () => {
      setRoomFullscreen(document.fullscreenElement === interviewPageRef.current);
    };
    document.addEventListener("fullscreenchange", syncFullscreen);
    return () => document.removeEventListener("fullscreenchange", syncFullscreen);
  }, []);

  useEffect(() => {
    if (detail?.mode !== "video" || !voiceEnabled || !question) return;
    if (lastSpokenQuestion.current === question) return;
    lastSpokenQuestion.current = question;
    speakQuestion();
  }, [detail?.mode, question, voiceEnabled]);

  function stopDevices() {
    discardRecording();
    mediaStream.current?.getTracks().forEach((track) => track.stop());
    mediaStream.current = null;
    speechRequestId.current += 1;
  }

  function handleMediaTrackEnded(track: MediaStreamTrack) {
    if (!mediaStream.current?.getTracks().includes(track)) return;
    stopDevices();
    setMediaReady(false);
    setVoiceTranscriptReady(false);
    setError("Camera or microphone disconnected. Re-enable both devices to continue the video interview.");
  }

  function discardRecording() {
    if (partialTimer.current !== null) {
      window.clearInterval(partialTimer.current);
      partialTimer.current = null;
    }
    const activeRecorder = recorder.current;
    if (activeRecorder?.state === "recording") {
      activeRecorder.ondataavailable = null;
      activeRecorder.onstop = null;
      activeRecorder.stop();
    }
    recorder.current = null;
    recordingChunks.current = [];
    setRecording(false);
    setLiveTranscribing(false);
  }

  function makeRecordingFormData(blob: Blob) {
    const suffix = blob.type.includes("ogg") ? ".ogg"
      : blob.type.includes("mp4") ? ".m4a" : ".webm";
    const formData = new FormData();
    formData.append("file", blob, `answer${suffix}`);
    return formData;
  }

  async function transcribeRecording(blob: Blob) {
    setTranscribing(true);
    setLiveTranscribing(false);
    setLiveTranscriptStatus("");
    setError("");
    try {
      const { data } = await api.post<{ transcript: string; offline: boolean }>(
        `/interviews/${id}/transcribe`,
        makeRecordingFormData(blob),
      );
      setAnswer([recordingBaseAnswer.current, data.transcript].filter(Boolean).join(" "));
      setVoiceTranscriptReady(Boolean(data.transcript.trim()));
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setTranscribing(false);
    }
  }

  function startRecording() {
    const audioTrack = mediaStream.current?.getAudioTracks().find((track) => track.enabled);
    if (!audioTrack || typeof MediaRecorder === "undefined") {
      setError("Local microphone recording is unavailable. Check your microphone or browser support.");
      return;
    }
    if (recorder.current?.state === "recording") return;
    if (microphoneAudioContext.current?.state === "suspended") {
      void microphoneAudioContext.current.resume().catch(() => {
        setError("The microphone level indicator could not start. Recording is still available.");
      });
    }
    try {
      const mimeType = [
        "audio/webm;codecs=opus",
        "audio/ogg;codecs=opus",
        "audio/mp4",
      ].find((candidate) => MediaRecorder.isTypeSupported(candidate));
      const audioOnlyStream = new MediaStream([audioTrack]);
      const instance = new MediaRecorder(
        audioOnlyStream,
        mimeType ? { mimeType } : undefined,
      );
      recordingChunks.current = [];
      recordingBaseAnswer.current = answer.trim();
      liveTranscriptRecognized.current = false;
      setLiveTranscriptStatus("Listening for your answer…");
      let partialRequestInFlight = false;
      const updateLiveTranscript = () => {
        if (
          partialRequestInFlight
          || recorder.current !== instance
          || instance.state !== "recording"
          || !recordingChunks.current.length
        ) return;
        const snapshot = new Blob(recordingChunks.current, { type: instance.mimeType });
        if (!snapshot.size) return;
        partialRequestInFlight = true;
        setLiveTranscribing(true);
        void api.post<{ transcript: string; offline: boolean }>(
          `/interviews/${id}/transcribe?partial=true`,
          makeRecordingFormData(snapshot),
        ).then(({ data }) => {
          if (recorder.current !== instance || instance.state !== "recording") return;
          const transcript = data.transcript.trim();
          if (transcript) {
            liveTranscriptRecognized.current = true;
            setAnswer([recordingBaseAnswer.current, transcript].filter(Boolean).join(" "));
            setVoiceTranscriptReady(true);
            setLiveTranscriptStatus("");
            setError("");
          } else if (!liveTranscriptRecognized.current) {
            setLiveTranscriptStatus("I haven't recognized speech yet. Check your microphone and keep speaking.");
          }
        }).catch((reason) => {
          if (recorder.current === instance && instance.state === "recording") {
            setLiveTranscriptStatus("");
            setError(errorMessage(reason));
          }
        }).finally(() => {
          partialRequestInFlight = false;
          if (recorder.current === instance) setLiveTranscribing(false);
        });
      };
      instance.ondataavailable = (event) => {
        if (event.data.size) recordingChunks.current.push(event.data);
      };
      instance.onerror = () => {
        if (recorder.current === instance) recorder.current = null;
        setRecording(false);
        setError("Microphone recording failed. Check your device permission and try again.");
      };
      instance.onstop = () => {
        if (partialTimer.current !== null) {
          window.clearInterval(partialTimer.current);
          partialTimer.current = null;
        }
        if (recorder.current === instance) recorder.current = null;
        setRecording(false);
        setLiveTranscribing(false);
        setLiveTranscriptStatus("");
        const blob = new Blob(recordingChunks.current, { type: instance.mimeType });
        recordingChunks.current = [];
        if (!blob.size) {
          setError("No audio was captured. Check the microphone and try again.");
          return;
        }
        void transcribeRecording(blob);
      };
      recorder.current = instance;
      instance.start(1000);
      partialTimer.current = window.setInterval(updateLiveTranscript, 6000);
      setError("");
      setRecording(true);
    } catch (reason) {
      recorder.current = null;
      setError(reason instanceof Error ? reason.message : "Could not start microphone recording.");
    }
  }

  function makeInterviewerUtterance(text: string) {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";
    utterance.rate = 0.94;
    const voices = window.speechSynthesis.getVoices();
    const preferredVoice = voices.find((voice) =>
      /female|samantha|jenny|aria|zira|susan|victoria|karen|google us english/i.test(voice.name)
      && voice.lang.toLowerCase().startsWith("en"),
    );
    if (preferredVoice) utterance.voice = preferredVoice;
    utterance.onstart = () => setSpeaking(true);
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    return utterance;
  }

  function speakQuestion() {
    if (!question || !("speechSynthesis" in window)) {
      setError("Speech playback is not available in this browser.");
      return;
    }
    const requestId = ++speechRequestId.current;
    window.speechSynthesis.cancel();
    const utterance = makeInterviewerUtterance(question);
    utterance.onend = () => {
      setSpeaking(false);
      if (requestId === speechRequestId.current && mediaReady) startRecording();
    };
    window.speechSynthesis.speak(utterance);
  }

  function startInterviewer() {
    if (!mediaReady) {
      setError("Turn on your camera and microphone before starting the video interview.");
      return;
    }
    if (!("speechSynthesis" in window)) {
      setError("Voice playback is unavailable. Switch to a text interview to continue.");
      return;
    }
    if (microphoneAudioContext.current?.state === "suspended") {
      void microphoneAudioContext.current.resume().catch(() => {
        setError("The microphone level indicator could not start. Recording is still available.");
      });
    }
    setError("");
    setVoiceEnabled(true);
    lastSpokenQuestion.current = question;
    const requestId = ++speechRequestId.current;
    window.speechSynthesis.cancel();
    const introduction = makeInterviewerUtterance(
      "Hello, I’m Maya, and I’ll guide your practice interview today. Sit comfortably upright and relax your shoulders. Look toward the camera from time to time, use natural gestures, and speak clearly. It’s fine to pause and think. Take your time and answer in your own words. Let’s begin.",
    );
    introduction.onend = () => {
      if (requestId !== speechRequestId.current) return;
      setSpeaking(false);
      speakQuestion();
    };
    window.speechSynthesis.speak(introduction);
  }

  function pauseInterviewer() {
    speechRequestId.current += 1;
    window.speechSynthesis?.cancel();
    setSpeaking(false);
    setVoiceEnabled(false);
  }

  async function toggleRoomFullscreen() {
    try {
      if (document.fullscreenElement === interviewPageRef.current) {
        await document.exitFullscreen();
      } else if (interviewPageRef.current?.requestFullscreen) {
        await interviewPageRef.current.requestFullscreen();
      } else {
        setError("Full-screen room mode is not supported by this browser.");
      }
    } catch (reason) {
      setError(reason instanceof Error ? `Could not open fullscreen: ${reason.message}` : "Could not open fullscreen.");
    }
  }

  async function enableCameraAndMicrophone() {
    setError("");
    if (!("speechSynthesis" in window)) {
      setError("Video interviews need browser speech playback. Choose Text interview in this browser instead.");
      return;
    }
    if (typeof MediaRecorder === "undefined") {
      setError("This browser does not support microphone recording. Update your browser or choose Text interview.");
      return;
    }
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Camera and microphone access is unavailable in this browser or page context.");
      }
      const activeStream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: "user" },
        audio: { autoGainControl: true, echoCancellation: true, noiseSuppression: true },
      });
      mediaStream.current = activeStream;
      setSelectedAudioInput(activeStream.getAudioTracks()[0]?.getSettings().deviceId ?? "");
      activeStream.getTracks().forEach((track) => {
        track.addEventListener("ended", () => {
          handleMediaTrackEnded(track);
        });
      });
      setMediaReady(true);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error
        ? `${reason.message} Camera and microphone access are required for video interviews.`
        : "Camera and microphone access are required for video interviews.");
    }
  }

  async function changeAudioInput(deviceId: string) {
    if (!deviceId || deviceId === selectedAudioInput) return;
    let replacement: MediaStream | null = null;
    setSwitchingAudioInput(true);
    try {
      replacement = await navigator.mediaDevices.getUserMedia({
        audio: {
          deviceId: { exact: deviceId },
          autoGainControl: true,
          echoCancellation: true,
          noiseSuppression: true,
        },
      });
      const audioTrack = replacement.getAudioTracks()[0];
      const currentStream = mediaStream.current;
      if (!audioTrack || !currentStream) {
        throw new Error("The selected microphone could not be opened.");
      }
      const nextStream = new MediaStream([...currentStream.getVideoTracks(), audioTrack]);
      mediaStream.current = nextStream;
      replacement = null;
      if (videoRef.current) videoRef.current.srcObject = nextStream;
      audioTrack.addEventListener("ended", () => handleMediaTrackEnded(audioTrack));
      currentStream.getAudioTracks().forEach((track) => track.stop());
      setSelectedAudioInput(audioTrack.getSettings().deviceId || deviceId);
      setError("");
    } catch (reason) {
      replacement?.getTracks().forEach((track) => track.stop());
      setError(reason instanceof Error
        ? `Could not switch microphone: ${reason.message}`
        : "Could not switch microphone. Check its permission and try again.");
    } finally {
      setSwitchingAudioInput(false);
    }
  }

  function toggleRecording() {
    setError("");
    if (recording) {
      recorder.current?.stop();
      return;
    }
    startRecording();
  }

  async function advance(path: "answers" | "skip") {
    if (path === "answers" && (recording || transcribing)) return;
    setBusy(true);
    setError("");
    if (path === "skip") discardRecording();
    speechRequestId.current += 1;
    window.speechSynthesis?.cancel();
    setSpeaking(false);
    lastSpokenQuestion.current = "";
    setVoiceTranscriptReady(false);
    try {
      const { data } = await api.post<StepResult>(`/interviews/${id}/${path}`, path === "answers" ? { answer } : {});
      setFeedback(data.feedback ?? null);
      if (detail?.mode === "chat") {
        setChatMessages((messages) => [
          ...messages,
          { role: "interviewer", text: question },
          {
            role: "candidate",
            text: path === "skip" ? "I chose to skip this question." : answer.trim(),
          },
        ]);
      }
      setAnswer("");
      if (data.status === "completed") { stopDevices(); onComplete(); return; }
      setQuestion(data.question ?? "");
      setQuestionNumber(data.question_number ?? questionNumber + 1);
      setTotalQuestions(data.total_questions);
    } catch (reason) { setError(errorMessage(reason)); }
    finally { setBusy(false); }
  }

  async function endInterview() {
    if (!window.confirm("End this practice session and open your report?")) return;
    setBusy(true);
    try {
      speechRequestId.current += 1;
      discardRecording();
      window.speechSynthesis?.cancel();
      setSpeaking(false);
      await api.post(`/interviews/${id}/end`);
      stopDevices();
      onComplete();
    } catch (reason) { setError(errorMessage(reason)); setBusy(false); }
  }

  async function finishAtTimeLimit() {
    setBusy(true);
    setError("");
    speechRequestId.current += 1;
    window.speechSynthesis?.cancel();
    setSpeaking(false);
    stopDevices();
    try {
      await api.post(`/interviews/${id}/end`);
      onComplete();
    } catch (reason) {
      setError(`Time is up, but the session could not be finished. ${errorMessage(reason)}`);
      setBusy(false);
    }
  }

  const total = totalQuestions;
  const progress = Math.min(100, ((questionNumber - 1) / total) * 100);
  const minutes = Math.floor(seconds / 60).toString().padStart(2, "0");
  const remaining = (seconds % 60).toString().padStart(2, "0");
  const timeExpired = seconds === 0;

  if (error && !detail) return <div className="notice notice-error">{error}<NavLink className="link-arrow" to="/">Back to overview</NavLink></div>;
  if (!detail) return <div className="loading-state">Getting the room ready…</div>;
  return <section className="interview-page" ref={interviewPageRef}>
    <div className="interview-topline"><NavLink to="/" className="back-link"><ArrowLeft size={16} /> Leave room</NavLink><div className="live-status"><span /> PRACTICE SESSION</div><div className="interview-clock"><Clock3 size={15} />{minutes}:{remaining}</div></div>
    {detail.mode !== "chat" && <>
      <div className="interview-heading"><div><div className="eyebrow">{detail.role.toUpperCase()} · {detail.difficulty.toUpperCase()}</div><h1>Take a breath. You've got this.</h1><p className="muted">One question at a time. Take the space you need to think.</p></div><div className="question-count">QUESTION <b>{String(questionNumber).padStart(2, "0")}</b><span> / {String(total).padStart(2, "0")}</span></div></div>
      <div className="progress-track"><span style={{ width: `${progress}%` }} /></div>
    </>}
    {detail.mode === "chat" ? <section className="chat-panel">
      <header className="chat-header">
        <div className="chat-interviewer-avatar">M</div>
        <div className="chat-interviewer-copy"><b>AI Interviewer</b><span><i />Maya is online · {detail.role}</span></div>
        <div className="chat-header-badges"><span>TURN {String(questionNumber).padStart(2, "0")} / {String(total).padStart(2, "0")}</span><span>PRIVATE SESSION</span></div>
      </header>
      <div className="chat-transcript" aria-live="polite" aria-label="Interview conversation">
        <div className="chat-intro">
          <p>Practice a real {detail.role} interview with Maya. Take your time and answer in your own words.</p>
          <span><Clock3 size={12} /> {detail.duration_minutes} minute session</span>
        </div>
        <div className="chat-message interviewer chat-greeting">
          <span className="chat-message-avatar interviewer-avatar">M</span>
          <div className="chat-bubble">
            <small>MAYA · INTERVIEWER</small>
            <p>Hi, I'm Maya. Thanks for joining today. I'll guide you through this {detail.role} interview one question at a time.</p>
          </div>
        </div>
        {chatMessages.map((message, index) => <div className={`chat-message ${message.role}`} key={`${index}-${message.role}`}>
          {message.role === "interviewer"
            ? <span className="chat-message-avatar interviewer-avatar">M</span>
            : <span className="chat-message-avatar candidate-avatar"><UserRound size={15} /></span>}
          <div className="chat-bubble">
            <small>{message.role === "interviewer" ? "MAYA · INTERVIEWER" : "YOU"}</small>
            <p>{message.text || "No response provided."}</p>
          </div>
        </div>)}
        {question && <div className="chat-message interviewer current-question">
          <span className="chat-message-avatar interviewer-avatar">M</span>
          <div className="chat-bubble">
            <small>MAYA · INTERVIEWER</small>
            <p>{question}</p>
          </div>
        </div>}
        {busy && <div className="chat-thinking"><span /><span /><span /> Maya is preparing your next question…</div>}
        <div ref={chatEndRef} />
      </div>
      {feedback && <div className="chat-feedback">
        <div className="chat-feedback-heading"><span><Check size={15} />Practice feedback</span><b>{Math.round(feedback.score)}/100</b></div>
        <p>{feedback.improvement_tip}</p>
        <FeedbackDetails feedback={feedback} />
        <small>Practice feedback is for learning, not a hiring decision.</small>
      </div>}
      <div className="chat-composer">
        <label className="sr-only" htmlFor="chat-answer">Your response</label>
        <textarea
          id="chat-answer"
          value={answer}
          onChange={(event) => setAnswer(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              if (!busy && answer.trim() && !timeExpired) void advance("answers");
            }
          }}
          placeholder="Write your response… (Enter to send, Shift+Enter for a new line)"
          rows={2}
          maxLength={12000}
          disabled={busy || timeExpired}
        />
        {error && <div className="notice notice-error">{error}</div>}
        <div className="chat-composer-actions">
          <button className="chat-skip" onClick={() => advance("skip")} disabled={busy || timeExpired}><SkipForward size={14} />Skip question</button>
          <span>{answer.length.toLocaleString()} / 12,000</span>
          <button className="chat-send-button" aria-label="Send response" title="Send response" onClick={() => advance("answers")} disabled={busy || timeExpired || !answer.trim()}>{busy ? <span className="chat-send-spinner" /> : <ArrowRight size={17} />}</button>
        </div>
      </div>
      <footer className="chat-room-footer"><span><Clock3 size={13} /> {Math.floor(elapsed / 60)} min elapsed</span><button className="end-button" onClick={endInterview} disabled={busy}>End interview <ArrowRight size={13} /></button></footer>
    </section> : detail.mode === "video" && !mediaReady ? <section className="video-permission-panel">
      <div className="permission-icon"><Camera size={24} /></div>
      <div className="eyebrow">VIDEO INTERVIEW SETUP</div>
      <h2>Camera and microphone are required</h2>
      <p>Maya asks each question aloud. As you answer, your words appear in the transcript every few seconds; stop recording to finalize and review it before submitting.</p>
      <div className="permission-checks"><span><Camera size={16} /><b>Camera on</b><small>Your preview stays in this room.</small></span><span><Mic size={16} /><b>Microphone on</b><small>Speak your answers; review the transcript before submitting.</small></span></div>
      {error && <div className="notice notice-error">{error}</div>}
      <button className="button button-primary permission-button" onClick={enableCameraAndMicrophone}><Camera size={16} /><Mic size={16} />Enable camera &amp; microphone</button>
      <p className="privacy-disclosure">Audio is sent only to this app's local backend for offline transcription and is deleted after processing. Video remains in your browser and is not uploaded.</p>
      <NavLink to="/" className="link-arrow">Use Text interview instead <ArrowRight size={14} /></NavLink>
    </section> : <div className={`room-grid ${detail.mode === "video" ? "video-mode" : ""}`}>
      {detail.mode === "video" && <aside className="avatar-panel">
        <div className="interviewer-card-heading"><div className="interviewer-title"><span className="interviewer-status-dot" /><span><b>Maya</b><small>Your AI practice interviewer</small></span></div><div className="interviewer-heading-actions"><span className="interviewer-live">{speaking ? "SPEAKING" : "READY"}</span><button className="fullscreen-button" onClick={toggleRoomFullscreen} aria-pressed={roomFullscreen} aria-label={roomFullscreen ? "Exit full-screen interview room" : "Open full-screen interview room"} title={roomFullscreen ? "Exit full-screen room" : "Full-screen interview room"}>{roomFullscreen ? <Minimize2 size={15} /> : <Maximize2 size={15} />}<span>{roomFullscreen ? "Exit room view" : "Full-room view"}</span></button></div></div>
        <div className={`avatar-scene ${speaking ? "speaking" : ""}`}>
          <div className="portrait-halo" />
          <div className="portrait-frame">
            <img className="avatar-portrait" src="/maya-interviewer-photo.jpg" alt="Photo portrait of a professional woman in a grey blazer" />
          </div>
          <div className="avatar-name">Maya <span>· AI practice interviewer</span></div>
          <div className="candidate-preview-frame">
            <video className="camera-preview" ref={videoRef} autoPlay muted playsInline />
            <span className="candidate-camera-label"><Camera size={11} /> YOU · CAMERA ON</span>
          </div>
        </div>
        {!voiceEnabled ? <button className="button button-primary interviewer-start" onClick={startInterviewer}><Volume2 size={16} />Start voice interview</button> : <div className="interviewer-controls"><span><Volume2 size={15} /> Maya will ask each question aloud</span><button className="interviewer-pause" onClick={pauseInterviewer}>Pause voice</button></div>}
        <div className="camera-coaching-tip"><b>On-camera tip</b><span>Sit comfortably upright, relax your shoulders, and use natural gestures.</span></div>
        <div className="device-status"><span><Camera size={13} /> CAMERA ON</span><span><Mic size={13} /> {recording ? "RECORDING" : transcribing || liveTranscribing ? "TRANSCRIBING LOCALLY" : "MICROPHONE READY"}</span></div>
        <div className="mic-input-control">
          <label htmlFor="microphone-input">Microphone input</label>
          <select
            id="microphone-input"
            value={selectedAudioInput}
            onChange={(event) => void changeAudioInput(event.currentTarget.value)}
            disabled={recording || transcribing || speaking || busy || switchingAudioInput}
          >
            {audioInputs.length
              ? audioInputs.map((device, index) => (
                <option key={device.deviceId} value={device.deviceId}>
                  {device.label || `Microphone ${index + 1}`}
                </option>
              ))
              : <option value={selectedAudioInput}>Default microphone</option>}
          </select>
          <div
            className="mic-level-track"
            role="meter"
            aria-label="Microphone input level"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={microphoneLevel}
          >
            <span style={{ width: `${microphoneLevel}%` }} />
          </div>
          <small>{microphoneLevel >= 8 ? "Sound is reaching the microphone." : "Speak to check microphone input."} Level stays on this device.</small>
        </div>
        <p className="small-muted">Speak after Maya finishes. Your transcript appears as you speak and is finalized when you stop.</p>
      </aside>}
      <div className="question-panel">
        <div className="question-card"><div className="question-label"><span className="question-mark">Q</span> {detail.mode === "video" ? "MAYA IS ASKING" : "YOUR QUESTION"}</div><h2>{question || "Your interview is complete."}</h2><button className="speak-button" onClick={speakQuestion} disabled={recording || transcribing || busy || timeExpired}>{speaking ? <Pause size={15} /> : <Volume2 size={15} />}{speaking ? "Speaking…" : "Replay question"}</button></div>
        {feedback && <div className="inline-feedback"><div className="feedback-header"><span><Check size={16} />{feedback.evaluation_method === "ollama-rag" ? "AI feedback · Ollama + RAG" : "Heuristic practice feedback"}</span><b>{Math.round(feedback.score)}/100</b></div><p>{feedback.improvement_tip}</p><FeedbackDetails feedback={feedback} /><small>Practice feedback is not a hiring decision or a guarantee of factual correctness.</small></div>}
        <label className="answer-label" htmlFor="candidate-answer">{detail.mode === "video" ? "YOUR SPOKEN ANSWER · REVIEW TRANSCRIPT" : "YOUR RESPONSE"} <span>{detail.mode === "video" ? "Edit the transcript if needed" : "Take your time"}</span></label>
        <textarea id="candidate-answer" value={answer} onChange={(event) => setAnswer(event.target.value)} disabled={detail.mode === "video" && (recording || transcribing)} placeholder={detail.mode === "video" ? "Your spoken answer will appear here. Speak after Maya finishes asking the question…" : "Start with the main point, then walk through your thinking…"} rows={7} maxLength={12000} />
        <div className="answer-meta"><span>{answer.length} characters{detail.mode === "video" && (recording ? liveTranscribing ? " · Updating transcript…" : " · Live transcript updates every few seconds" : transcribing ? " · Finalizing transcript locally…" : voiceTranscriptReady ? " · Transcript ready to review" : " · Waiting for spoken answer")}</span>{detail.mode === "video" && <button className={`mic-button ${recording ? "listening" : ""}`} onClick={toggleRecording} disabled={speaking || busy || transcribing || timeExpired}>{recording ? <MicOff size={16} /> : <Mic size={16} />}{recording ? "Stop & review" : voiceTranscriptReady ? "Record more" : "Start speaking"}</button>}</div>
        {detail.mode === "video" && <p className="transcript-hint" aria-live="polite">{liveTranscriptStatus || "Your answer must come through the microphone. Review the transcript before submitting."}</p>}
        {error && <div className="notice notice-error">{error}</div>}
        <div className="answer-actions"><button className="button button-subtle" onClick={() => advance("skip")} disabled={busy || transcribing || timeExpired}><SkipForward size={15} />Skip question</button><button className="button button-primary" onClick={() => advance("answers")} disabled={busy || transcribing || timeExpired || !answer.trim() || (detail.mode === "video" && (!voiceTranscriptReady || recording))}>{busy ? "Saving…" : detail.mode === "video" ? "Review & submit" : "Submit answer"} <Send size={15} /></button></div>
        <div className="room-foot"><span><Clock3 size={14} /> {Math.floor(elapsed / 60)} min elapsed</span><button className="end-button" onClick={endInterview} disabled={busy || transcribing}>End interview <ArrowRight size={14} /></button></div>
      </div>
    </div>}
  </section>;
}

function FeedbackDetails({ feedback }: { feedback: Feedback }) {
  const sections = [
    { title: "What worked", items: feedback.correct_points },
    { title: "To strengthen", items: feedback.missing_points },
    { title: "Claims to review", items: feedback.incorrect_points },
    { title: "Answer evidence", items: feedback.evidence },
  ].filter((section) => section.items.length);
  return <div className="feedback-details">
    <div className="feedback-dimensions">{Object.entries(feedback.dimensions).map(([name, score]) => <span key={name}>{name.replace(/_/g, " ")} <b>{Math.round(score)}</b></span>)}</div>
    {sections.map((section) => <div className="feedback-detail-section" key={section.title}><b>{section.title}</b><ul>{section.items.map((item, index) => <li key={`${section.title}-${index}`}>{item}</li>)}</ul></div>)}
    {feedback.sources?.length ? <div className="feedback-sources"><b>Retrieved rubric references:</b> {feedback.sources.join(" · ")}</div> : null}
  </div>;
}
