import { useEffect, useState } from "react";
import { ChevronDown, ChevronUp, Lock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { Instrumento } from "@/types";

interface ChipsFuentesProps {
  instrumentos: Instrumento[];
  miId: string;
}

/** Con más fuentes que esto la lista empieza contraída (2 dic 2026): con muchas tapaba el chat. */
const CONTRAER_DESDE = 6;

export function ChipsFuentes({ instrumentos, miId }: ChipsFuentesProps) {
  const muchas = instrumentos.length > CONTRAER_DESDE;
  const [abierta, setAbierta] = useState(!muchas);
  useEffect(() => setAbierta(!muchas), [muchas]);

  if (instrumentos.length === 0) return null;
  const n = instrumentos.length;

  return (
    <div className="px-4 pb-2 pt-3">
      <div className="flex items-center gap-2">
        <span className="text-xs font-medium text-muted-foreground">
          Fuentes ({n} instrumento{n === 1 ? "" : "s"})
        </span>
        <Button
          variant="ghost"
          size="sm"
          className="h-6 gap-1 px-2 text-xs text-muted-foreground"
          onClick={() => setAbierta((a) => !a)}
          aria-expanded={abierta}
        >
          {abierta ? (
            <>
              <ChevronUp className="size-3" aria-hidden /> Ocultar
            </>
          ) : (
            <>
              <ChevronDown className="size-3" aria-hidden /> Mostrar
            </>
          )}
        </Button>
      </div>
      {abierta && (
        // Alto máximo con scroll propio: aunque haya muchas fuentes, el chat sigue a la vista.
        <div className="mt-1.5 flex max-h-24 flex-wrap gap-1.5 overflow-y-auto">
          {instrumentos.map((ins) => {
            const ajeno = ins.autorId !== miId;
            return (
              <span
                key={ins.id}
                title={ins.titulo}
                className={cn(
                  "inline-flex max-w-[180px] items-center gap-1 truncate rounded-full border px-2.5 py-0.5 text-xs font-medium",
                  ajeno
                    ? "border-border bg-muted text-muted-foreground"
                    : "border-primary/20 bg-primary/10 text-primary",
                )}
              >
                {ajeno && <Lock className="size-2.5 shrink-0" />}
                <span className="truncate">{ins.titulo}</span>
              </span>
            );
          })}
        </div>
      )}
    </div>
  );
}
