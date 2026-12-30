import { useEffect, useRef } from "react";
import { Link } from "react-router-dom";

import { formatClock } from "../lib/roomFlow";

function AnswerPlayer({ blob }) {
  const videoRef = useRef(null);

  useEffect(() => {
    const url = URL.createObjectURL(blob);
    videoRef.current.src = url;
    return () => URL.revokeObjectURL(url);
  }, [blob]);

  return <video ref={videoRef} controls playsInline className="mt-2 aspect-video w-full max-w-md rounded-md bg-black" />;
}

export default function AnswerReview({ questions, answers }) {
  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold text-gray-900">Interview complete</h2>
        <p className="mt-1 text-sm text-gray-600">
          Well done. Your recordings are shown below so you can check that recording works. They exist only in this
          browser tab, and they are discarded when you leave this page.
        </p>
      </div>
      <ol className="space-y-5">
        {questions.map((question) => {
          const answer = answers.find((a) => a.position === question.position);
          return (
            <li key={question.position} className="rounded-md border border-gray-200 p-4">
              <p className="text-sm font-medium text-gray-900">
                {question.position}. {question.text}
              </p>
              {answer && answer.blob ? (
                <>
                  <p className="mt-1 text-xs text-gray-500">
                    Answer length {formatClock(answer.durationSeconds)} · {Math.round(answer.blob.size / 1024)} KB ·{" "}
                    {answer.mimeType}
                  </p>
                  <AnswerPlayer blob={answer.blob} />
                </>
              ) : (
                <p className="mt-1 text-sm text-red-600">{(answer && answer.error) || "This answer was not recorded."}</p>
              )}
            </li>
          );
        })}
      </ol>
      <Link to="/interview-setup" className="inline-block text-sm font-medium text-indigo-600 hover:underline">
        Back to my interviews
      </Link>
    </div>
  );
}