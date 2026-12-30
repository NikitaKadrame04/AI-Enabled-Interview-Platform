import { useState } from "react";

import { describeMediaError, getSupportProblems, MEDIA_CONSTRAINTS } from "../lib/media";
import { speakTestSentence, speechAvailable } from "../lib/speech";
import CameraPreview from "./CameraPreview";
import MicMeter from "./MicMeter";

function Check({ ok, children }) {
  return (
    <li className="flex items-start gap-2 text-sm">
      <span className={ok ? "text-green-600" : "text-gray-400"} aria-hidden="true">
        {ok ? "✔" : "○"}
      </span>
      <span className={ok ? "text-gray-900" : "text-gray-600"}>{children}</span>
    </li>
  );
}

// Asks for the camera and microphone and checks that they work. The page that owns this component keeps
// the stream, so it can use it for recording and switch it off when the interview is left.
export default function DeviceCheck({ stream, onStream, onContinue }) {
  const [error, setError] = useState(null);
  const [asking, setAsking] = useState(false);
  const [micHeard, setMicHeard] = useState(false);
  const [voiceTested, setVoiceTested] = useState(false);
  const [voiceHeard, setVoiceHeard] = useState(false);

  const problems = getSupportProblems({
    isSecureContext: globalThis.isSecureContext,
    mediaDevices: globalThis.navigator && globalThis.navigator.mediaDevices,
    MediaRecorder: globalThis.MediaRecorder,
  });
  const canSpeak = speechAvailable();

  async function requestDevices() {
    setAsking(true);
    setError(null);
    try {
      onStream(await navigator.mediaDevices.getUserMedia(MEDIA_CONSTRAINTS));
    } catch (err) {
      setError(describeMediaError(err));
    } finally {
      setAsking(false);
    }
  }

  if (problems.length > 0) {
    return (
      <div role="alert" className="rounded-md bg-red-50 p-4 text-sm text-red-700">
        <p className="font-semibold">This browser cannot run the interview.</p>
        <ul className="mt-2 list-disc pl-5">
          {problems.map((problem) => (
            <li key={problem}>{problem}</li>
          ))}
        </ul>
      </div>
    );
  }

  const cameraOn = Boolean(stream) && stream.getVideoTracks().some((track) => track.readyState === "live");
  const ready = cameraOn && micHeard && (!canSpeak || voiceHeard);

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-lg font-semibold text-gray-900">Check your camera, microphone and speakers</h2>
        <p className="mt-1 text-sm text-gray-600">
          Nothing is recorded during this check. Sit facing a light, keep your face in the middle of the picture,
          and use a quiet room. Headphones are recommended so the questions are not picked up by your microphone.
        </p>
      </div>

      {!stream ? (
        <div>
          <button
            type="button"
            onClick={requestDevices}
            disabled={asking}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {asking ? "Waiting for permission..." : "Turn on camera and microphone"}
          </button>
          <p className="mt-2 text-sm text-gray-500">Your browser will ask for permission. Choose Allow.</p>
        </div>
      ) : (
        <div className="grid gap-5 md:grid-cols-2">
          <CameraPreview stream={stream} className="aspect-video w-full rounded-lg" />
          <div className="space-y-4">
            <div>
              <p className="mb-1 text-sm font-medium text-gray-700">Microphone level</p>
              <MicMeter stream={stream} onHeard={() => setMicHeard(true)} />
            </div>
            <div>
              {canSpeak ? (
                <>
                  <button
                    type="button"
                    onClick={() => {
                      setVoiceTested(true);
                      speakTestSentence(() => {});
                    }}
                    className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
                  >
                    Play a test sentence
                  </button>
                  {voiceTested && (
                    <label className="mt-2 flex items-center gap-2 text-sm text-gray-700">
                      <input type="checkbox" checked={voiceHeard} onChange={(e) => setVoiceHeard(e.target.checked)} />
                      I could hear the voice clearly
                    </label>
                  )}
                </>
              ) : (
                <p className="text-sm text-amber-700">
                  Voice playback is not available in this browser, so the questions will be shown as text only.
                </p>
              )}
            </div>
            <ul className="space-y-1">
              <Check ok={cameraOn}>Camera is on</Check>
              <Check ok={micHeard}>{micHeard ? "Microphone hears you" : "Say a few words so we can hear you"}</Check>
              {canSpeak && <Check ok={voiceHeard}>You can hear the interviewer voice</Check>}
            </ul>
          </div>
        </div>
      )}

      {error && (
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {stream && (
        <button
          type="button"
          onClick={onContinue}
          disabled={!ready}
          className="rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          Continue to the interview
        </button>
      )}
    </div>
  );
}