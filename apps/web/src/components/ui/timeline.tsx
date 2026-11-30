"use client";

import { useEffect, useRef } from "react";

// Frise : la ligne se trace et les points apparaissent un à un quand elle entre dans l'écran
// (IntersectionObserver, un seul déclencheur). Sans JS, ou avant l'hydratation, la frise est
// affichée complète : on ne la « prépare » (data-armed) qu'une fois le JavaScript actif.
export type TimelineItem = { when: string; title: string; text?: string };

function Timeline({ items }: { items: readonly TimelineItem[] }) {
  const ref = useRef<HTMLOListElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (typeof IntersectionObserver === "undefined") return; // repli : frise complète, non armée
    // On modifie directement le DOM (attribut et classe) plutôt que l'état React : c'est de la pure
    // présentation, qui ne doit pas relancer un rendu, et className reste ainsi stable.
    el.setAttribute("data-armed", "");
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0]?.isIntersecting) {
          el.classList.add("is-in");
          observer.disconnect();
        }
      },
      { threshold: 0.35 },
    );
    observer.observe(el);
    return () => {
      observer.disconnect();
      el.removeAttribute("data-armed");
    };
  }, []);

  return (
    <ol ref={ref} className="timeline">
      {items.map((item, index) => (
        <li key={`${item.when}-${item.title}`} style={{ "--k": index } as React.CSSProperties}>
          <span className="when">{item.when}</span>
          <span className="track" aria-hidden="true">
            <i className="node" />
            <i className="rail" />
          </span>
          <div className="what">
            <h3>{item.title}</h3>
            {item.text && <p>{item.text}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}

export { Timeline };
