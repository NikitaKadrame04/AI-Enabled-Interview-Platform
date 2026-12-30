import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { getInterview } from "../api/interviews";
import DeviceCheck from "../components/DeviceCheck";
import RoomSession from "../components/RoomSession";
import { describeError } from "../lib/format";
import { pickMimeType, stopStream } from "../lib/media";

export default function InterviewRoom() {
  const { id } = useParams();
  const [interview, setInterview] = useState(null);
  const [error, setError] = useState(null);
  const [stream, setStream] = useState(null);
  const [mimeType, setMimeType] = useState(null); // null while the device check is still going on
  const streamRef = useRef(null);

  useEffect(() => {
    let ignore = false;
    getInterview(id)
      .then((data) => {
        if (!ignore) setInterview(data);
      })
      .catch((err) => {
        if (!ignore) setError(describeError(err));
      });
    return () => {
      ignore = true;
    };
  }, [id]);

  // Whatever happens, the camera and microphone are switched off when this page is left.
  useEffect(() => () => stopStream(streamRef.current), []);

  function handleStream(newStream) {
    stopStream(streamRef.current);
    streamRef.current = newStream;
    setStream(newStream);
  }

  function handleContinue() {
    setMimeType(pickMimeType((type) => MediaRecorder.isTypeSupported(type)));
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 px-4 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Interview room</h1>
        <Link to="/interview-setup" className="text-sm font-medium text-indigo-600 hover:underline">
          Back to my interviews
        </Link>
      </div>

      {error && (
        <p role="alert" className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}
      {!interview && !error && <p className="text-gray-500">Loading...</p>}

      {interview && (
        <div className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
          {mimeType === null ? (
            <DeviceCheck stream={stream} onStream={handleStream} onContinue={handleContinue} />
          ) : (
            <RoomSession interview={interview} stream={stream} mimeType={mimeType} />
          )}
        </div>
      )}
    </div>
  );
}