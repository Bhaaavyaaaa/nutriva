import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/geist"; // bundled Geist Sans (offline-safe for the viva)
import "@/index.css";
import App from "@/App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
