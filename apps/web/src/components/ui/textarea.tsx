import type { ComponentProps } from "react";
import { cn } from "@/lib/utils";
import { fieldClass } from "@/components/ui/input";

function Textarea({ className, ...props }: ComponentProps<"textarea">) {
  return (
    <textarea data-slot="textarea" className={cn(fieldClass, "py-2.5", className)} {...props} />
  );
}

export { Textarea };
