"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ComponentProps } from "react";

import { cn } from "@/lib/utils";

// Lien de navigation : texte simple ; la page courante est soulignée d'un trait orange de 2 px.
export function NavLink({ href, className, ...props }: ComponentProps<typeof Link>) {
  const pathname = usePathname();
  const current = pathname === href;
  return (
    <Link
      href={href}
      aria-current={current ? "page" : undefined}
      className={cn(
        "py-1.5 text-sm font-medium whitespace-nowrap text-ink-soft hover:text-ink",
        current && "text-ink shadow-[inset_0_-2px_0_var(--orange-500)]",
        className,
      )}
      {...props}
    />
  );
}
