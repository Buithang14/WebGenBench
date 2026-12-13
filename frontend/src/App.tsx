import React from "react";
import { AppProviders } from "./providers/AppProviders";
import { AppRouter } from "./routers/AppRouter";

export const App: React.FC = () => (
  <AppProviders>
    <AppRouter />
  </AppProviders>
);

export default App;
