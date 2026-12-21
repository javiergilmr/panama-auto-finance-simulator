import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { lazy, StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { Layout } from "./components/Layout";
import { SettingsProvider } from "./hooks/useSettings";
import "./index.css";
import { NotFound, PageError } from "./pages/NotFound";
import { ApiError } from "./services/api";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      refetchOnWindowFocus: false,
      // Client errors will not fix themselves; network and server errors might.
      retry: (count, error) => count < 2 && !(error instanceof ApiError && error.status < 500),
    },
  },
});

const router = createBrowserRouter([
  {
    Component: Layout,
    children: [
      {
        ErrorBoundary: PageError,
        children: [
          { index: true, Component: lazy(() => import("./pages/Overview")) },
          { path: "catalog", Component: lazy(() => import("./pages/Catalog")) },
          { path: "calculator", Component: lazy(() => import("./pages/Calculator")) },
          { path: "compare", Component: lazy(() => import("./pages/Compare")) },
          { path: "insurance", Component: lazy(() => import("./pages/Insurance")) },
          { path: "history", Component: lazy(() => import("./pages/PriceHistory")) },
          { path: "pipeline", Component: lazy(() => import("./pages/Pipeline")) },
          { path: "about", Component: lazy(() => import("./pages/About")) },
          { path: "*", Component: NotFound },
        ],
      },
    ],
  },
]);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <SettingsProvider>
        <RouterProvider router={router} />
      </SettingsProvider>
    </QueryClientProvider>
  </StrictMode>,
);
