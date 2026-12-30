import { useEffect, useRef, useState } from "react";

// Counts down from `seconds`, then calls onDone once. Shows nothing itself: it hands the remaining
// seconds to `children`, a function that returns what to display. Mount it fresh to start it again.
export default function Countdown({ seconds, onDone, children }) {
  const [remaining, setRemaining] = useState(seconds);
  const onDoneRef = useRef(onDone);

  useEffect(() => {
    onDoneRef.current = onDone;
  });

  useEffect(() => {
    const deadline = Date.now() + seconds * 1000;
    const timer = setInterval(() => {
      const left = (deadline - Date.now()) / 1000;
      if (left <= 0) {
        clearInterval(timer);
        setRemaining(0);
        onDoneRef.current();
      } else {
        setRemaining(left);
      }
    }, 200);
    return () => clearInterval(timer);
  }, [seconds]);

  return children(remaining);
}