import { useEffect, useRef, useState } from "react";

import { levelFromSamples, MIC_HEARD_THRESHOLD } from "../lib/media";

// A bar that moves with the loudness of the microphone. Calls onHeard when the voice is loud enough.
export default function MicMeter({ stream, onHeard }) {
  const [level, setLevel] = useState(0);
  const onHeardRef = useRef(onHeard);

  useEffect(() => {
    onHeardRef.current = onHeard;
  });

  useEffect(() => {
    const AudioContextClass = globalThis.AudioContext || globalThis.webkitAudioContext;
    if (!AudioContextClass || stream.getAudioTracks().length === 0) return undefined;

    const context = new AudioContextClass();
    context.resume();
    const source = context.createMediaStreamSource(stream);
    const analyser = context.createAnalyser();
    analyser.fftSize = 1024;
    source.connect(analyser);
    const samples = new Uint8Array(analyser.fftSize);

    let frame = 0;
    let lastUpdate = 0;
    const tick = (time) => {
      analyser.getByteTimeDomainData(samples);
      const loudness = levelFromSamples(samples);
      if (time - lastUpdate > 80) {
        lastUpdate = time;
        setLevel(loudness);
      }
      if (loudness > MIC_HEARD_THRESHOLD) onHeardRef.current();
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);

    return () => {
      cancelAnimationFrame(frame);
      source.disconnect();
      context.close();
    };
  }, [stream]);

  const width = Math.min(100, Math.round(level * 600));
  return (
    <div
      className="h-3 w-full overflow-hidden rounded-full bg-gray-200"
      role="meter"
      aria-label="Microphone level"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={width}
    >
      <div className="h-full bg-green-500 transition-[width] duration-75" style={{ width: `${width}%` }} />
    </div>
  );
}