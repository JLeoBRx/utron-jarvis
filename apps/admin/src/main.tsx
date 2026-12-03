import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import "@kobi/design-tokens/fonts.css";
import "@kobi/design-tokens/tokens.css";
import "./admin.css";

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
