import type { CSSProperties } from "react";

// Le soleil : trois couches (demi-disque net, reflet flou, halo qui respire), purement décoratives
// (aria-hidden). La taille se règle avec la variable CSS --s ; l'animation de lever (2,2 s) est
// définie dans components.css et saute à l'état final en « mouvement réduit ».
function Sun({ size, className }: { size?: string; className?: string }) {
  return (
    <div
      className={className ? `sun ${className}` : "sun"}
      aria-hidden="true"
      style={size ? ({ "--s": size } as CSSProperties) : undefined}
    >
      <i className="sun-glow" />
      <div className="sun-top">
        <i className="sun-disc" />
      </div>
      <div className="sun-reflect">
        <i className="sun-disc" />
      </div>
    </div>
  );
}

export { Sun };
