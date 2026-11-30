"use client";

import { useEffect, useState, type ReactNode } from "react";

// Notification : surgit en bas de l'écran, se retire seule. role="status" : annoncée poliment
// aux lecteurs d'écran, sans voler le focus. onClose est appelé quand elle a fini de sortir.
function Toast({
  children,
  onClose,
  duration = 3200,
}: {
  children: ReactNode;
  onClose: () => void;
  duration?: number;
}) {
  const [leaving, setLeaving] = useState(false);

  useEffect(() => {
    const leave = setTimeout(() => setLeaving(true), duration - 300);
    const close = setTimeout(onClose, duration);
    return () => {
      clearTimeout(leave);
      clearTimeout(close);
    };
  }, [duration, onClose]);

  return (
    <div role="status" className={leaving ? "toast is-out" : "toast"}>
      {children}
    </div>
  );
}

export { Toast };
