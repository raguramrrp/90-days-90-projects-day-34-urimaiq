import React from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppProvider } from "./contexts/AppContext";
import { MainLayout } from "./layouts/MainLayout";
import { HomePage } from "./pages/HomePage";
import { DiscoverPage } from "./pages/DiscoverPage";
import { SchemeDetailPage } from "./pages/SchemeDetailPage";
import { EligibilityPage } from "./pages/EligibilityPage";
import { ComparePage } from "./pages/ComparePage";
import { MyBenefitsPage } from "./pages/MyBenefitsPage";
import { UpdatesPage } from "./pages/UpdatesPage";
import { SupportPage } from "./pages/SupportPage";
import { AuthPage } from "./pages/AuthPage";
import { AdminPage } from "./pages/AdminPage";

export const AppRoutes: React.FC = () => (
  <MainLayout>
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/discover" element={<DiscoverPage />} />
      <Route path="/schemes/:slug" element={<SchemeDetailPage />} />
      <Route path="/eligibility" element={<EligibilityPage />} />
      <Route path="/compare" element={<ComparePage />} />
      <Route path="/my-benefits" element={<MyBenefitsPage />} />
      <Route path="/updates" element={<UpdatesPage />} />
      <Route path="/support" element={<SupportPage />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/admin" element={<AdminPage />} />
    </Routes>
  </MainLayout>
);

export function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AppProvider>
  );
}

export default App;
