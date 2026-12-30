import { useEffect, useReducer, useRef } from "react";

import { startRecording } from "../lib/recorder";
import { COUNTDOWN_SECONDS, formatClock, initialRoomState, MIN_ANSWER_SECONDS, roomReducer } from "../lib/roomFlow";
import { cancelSpeech, speak } from "../lib/speech";
import AnswerReview from "./AnswerReview";
import CameraPreview from "./CameraPreview";
import Countdown from "./Countdown";

// Runs the interview: reads each question aloud, counts down, records the answer, and moves on.
export default function RoomSession({ interview, stream, mimeType }) {
  const questions = interview.questions;
  const [state, dispatch] = useReducer(roomReducer, questions.length, initialRoomState);
  const recorderRef = useRef(null);
  const stoppingRef = useRef(false);
  const question = questions[state.index];

  // Read the question aloud when it is asked. Leaving this step (or skipping) cancels the speech.
  useEffect(() => {
    if (state.phase !== "asking") return undefined;
    return speak(question.text, () => dispatch({ type: "SPEECH_DONE" }));
  }, [state.phase, question.text]);

  // Warn before the page is closed or reloaded in the middle of an interview.
  useEffect(() => {
    if (state.phase === "intro" || state.phase === "finished") return undefined;
    const warn = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [state.phase]);

  // When the room is left, stop any speech and recording that is still going.
  useEffect(
    () => () => {
      cancelSpeech();
      if (recorderRef.current) recorderRef.current.stop().catch(() => {});
    },
    [],
  );

  function handleCountdownDone() {
    try {
      recorderRef.current = startRecording(stream, mimeType);
      stoppingRef.current = false;
      dispatch({ type: "COUNTDOWN_DONE" });
    } catch (error) {
      dispatch({
        type: "ANSWER_SAVED",
        answer: { position: question.position, blob: null, durationSeconds: 0, error: `Recording could not start: ${error.message}` },
      });
    }
  }

  async function finishAnswer() {
    if (stoppingRef.current || !recorderRef.current) return;
    stoppingRef.current = true;
    const recorder = recorderRef.current;
    try {
      const result = await recorder.stop();
      dispatch({ type: "ANSWER_SAVED", answer: { position: question.position, ...result } });
    } catch (error) {
      dispatch({
        type: "ANSWER_SAVED",
        answer: { position: question.position, blob: null, durationSeconds: 0, error: `Recording failed: ${error.message}` },
      });
    } finally {
      recorderRef.current = null;
    }
  }

  if (state.phase === "finished") {
    return <AnswerReview questions={questions} answers={state.answers} />;
  }

  if (state.phase === "intro") {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold text-gray-900">Ready to begin?</h2>
        <ul className="list-disc space-y-1 pl-5 text-sm text-gray-700">
          <li>There are {questions.length} questions. Each one is read aloud and shown on the screen.</li>
          <li>After a {COUNTDOWN_SECONDS}-second countdown, recording starts and you have {formatClock(interview.seconds_per_answer)} to answer.</li>
          <li>You can finish an answer early once you have spoken for {MIN_ANSWER_SECONDS} seconds. You cannot go back to a question.</li>
          <li>Look at the camera and speak as you would in a real interview.</li>
        </ul>
        <button
          type="button"
          onClick={() => dispatch({ type: "START" })}
          className="rounded-md bg-green-600 px-4 py-2 text-sm font-medium text-white hover:bg-green-700"
        >
          Start interview
        </button>
      </div>
    );
  }

  const answered = state.phase === "answered";
  const lastAnswer = answered ? state.answers[state.answers.length - 1] : null;
  const progress = ((state.index + (answered ? 1 : 0)) / state.total) * 100;

  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-center justify-between text-sm text-gray-600">
          <span>
            Question {state.index + 1} of {state.total}
          </span>
          <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs">{question.question_type}</span>
        </div>
        <div className="mt-1 h-2 overflow-hidden rounded-full bg-gray-100">
          <div className="h-full bg-indigo-500 transition-all" style={{ width: `${progress}%` }} />
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-[1fr_16rem]">
        <div className="space-y-4">
          <p className="rounded-md bg-indigo-50 p-4 text-lg text-gray-900">{question.text}</p>

          {state.phase === "asking" && (
            <div className="flex items-center gap-3 text-sm text-gray-600">
              <span>Listen to the question...</span>
              <button
                type="button"
                onClick={() => dispatch({ type: "SPEECH_DONE" })}
                className="font-medium text-indigo-600 hover:underline"
              >
                Skip audio
              </button>
            </div>
          )}

          {state.phase === "countdown" && (
            <Countdown seconds={COUNTDOWN_SECONDS} onDone={handleCountdownDone}>
              {(remaining) => (
                <p className="text-2xl font-semibold text-amber-600" aria-live="polite">
                  Get ready. Recording starts in {Math.max(1, Math.ceil(remaining))}
                </p>
              )}
            </Countdown>
          )}

          {state.phase === "recording" && (
            <Countdown seconds={interview.seconds_per_answer} onDone={finishAnswer}>
              {(remaining) => {
                const elapsed = interview.seconds_per_answer - remaining;
                return (
                  <div className="space-y-3">
                    <p className="flex items-center gap-2 text-sm font-medium text-red-600">
                      <span className="h-3 w-3 animate-pulse rounded-full bg-red-600" aria-hidden="true" />
                      Recording
                    </p>
                    <p className="text-4xl font-bold tabular-nums text-gray-900" aria-label="Time left">
                      {formatClock(remaining)}
                    </p>
                    <button
                      type="button"
                      onClick={finishAnswer}
                      disabled={elapsed < MIN_ANSWER_SECONDS}
                      className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      Finish answer
                    </button>
                  </div>
                );
              }}
            </Countdown>
          )}

          {answered && (
            <div className="space-y-3">
              {lastAnswer.blob ? (
                <p className="text-sm text-green-700">Answer recorded ({formatClock(lastAnswer.durationSeconds)}).</p>
              ) : (
                <p role="alert" className="text-sm text-red-600">
                  {lastAnswer.error}
                </p>
              )}
              <button
                type="button"
                onClick={() => dispatch({ type: "NEXT" })}
                className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
              >
                {state.index + 1 < state.total ? "Next question" : "Finish interview"}
              </button>
            </div>
          )}
        </div>

        <CameraPreview stream={stream} className="aspect-[4/3] w-full rounded-lg md:w-64" />
      </div>
    </div>
  );
}
