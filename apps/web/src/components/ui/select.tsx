import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";
import { fieldClass } from "@/components/ui/input";

// <select> natif : accessible au clavier et sur mobile sans code en plus.
function Select({ className, ...props }: ComponentProps<"select">) {
  return <select data-slot="select" className={cn(fieldClass, "h-10", className)} {...props} />;
}

export { Select };
