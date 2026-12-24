import { Button } from "../../shared/ui/button.jsx";
import React from "react";
import { useState } from "react";
import { Moon, Palette, Sun } from "lucide-react";

export function Theme() {
  const [theme, set] = useState(
    document.documentElement.dataset.theme || "tint",
  );
  const Icon = theme === "dark" ? Moon : theme === "brand" ? Palette : Sun;
  return (
    <Button
      variant="ghost"
      aria-label="Switch theme"
      title="Switch theme"
      onClick={() => {
        const next =
          theme === "tint" ? "dark" : theme === "dark" ? "brand" : "tint";
        document.documentElement.dataset.theme = next;
        set(next);
        try {
          localStorage.setItem("shiftsync-theme", next);
        } catch {}
      }}
    >
      <Icon />
      <span>{{ dark: "Dark", brand: "Blue", tint: "Light" }[theme]} theme</span>
    </Button>
  );
}
