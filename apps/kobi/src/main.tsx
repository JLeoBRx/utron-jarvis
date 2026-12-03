import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import "@kobi/design-tokens/fonts.css";
import "@kobi/design-tokens/tokens.css";
import "@kobi/ui/styles.css";
import symbolUrl from "@kobi/design-tokens/symbol.svg";

import { App } from "./App";
import "./app.css";

const icon = document.createElement("link");
icon.rel = "icon";
icon.type = "image/svg+xml";
icon.href = symbolUrl;
document.head.append(icon);

createRoot(document.getElementById("raiz") as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
