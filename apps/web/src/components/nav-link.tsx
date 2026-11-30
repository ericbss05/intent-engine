"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ComponentProps } from "react";

import { cn } from "@/lib/utils";

// Lien de navigation : aria-current="page" sur la page courante. Le style (texte orange foncé et
// point orange) est porté par `.nav a[aria-current="page"]` dans components.css, donc le repère
// ne repose pas que sur la couleur : le point apparaît aussi.
export function NavLink({ href, className, ...props }: ComponentProps<typeof Link>) {
  const pathname = usePathname();
  const current = pathname === href;
  return (
    <Link
      href={href}
      aria-current={current ? "page" : undefined}
      className={cn("whitespace-nowrap", className)}
      {...props}
    />
  );
}
