import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "./index.css";
import { AuthProvider } from "./lib/auth";
import { LanguageProvider } from "./lib/i18n";
import { applyTheme, initialTheme } from "./lib/theme";

applyTheme(initialTheme());
// The hero's entrance (tasteskill motion.md): the kit sets these from an inline head script, which the API's CSP
// (script-src 'self') does not allow, so they are set here, before the first render. m-enter-done is the 700 ms
// safety mark after which nothing may still be waiting to enter.
document.documentElement.classList.add("m-enter");
window.setTimeout(() => document.documentElement.classList.add("m-enter-done"), 700);
const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1, staleTime: 10_000 } },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <LanguageProvider>
            <App />
          </LanguageProvider>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
);
