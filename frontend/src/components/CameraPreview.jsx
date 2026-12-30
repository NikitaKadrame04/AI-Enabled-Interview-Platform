import { useEffect, useRef } from "react";

// Shows the live camera. The picture is mirrored like a bathroom mirror because that feels natural, but
// only the preview is mirrored: the recording itself is not.
export default function CameraPreview({ stream, className = "" }) {
  const videoRef = useRef(null);

  useEffect(() => {
    const video = videoRef.current;
    if (video) video.srcObject = stream;
    return () => {
      if (video) video.srcObject = null;
    };
  }, [stream]);

  return (
    <video
      ref={videoRef}
      autoPlay
      muted
      playsInline
      aria-label="Your camera"
      className={`-scale-x-100 bg-black object-cover ${className}`}
    />
  );
}