import React from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { useAppState } from "./context/AppStateContext";
import { AuthPage, SetupPage } from "./pages/AuthPage";
import { CartPage } from "./pages/CartPage";
import { CheckoutPage } from "./pages/CheckoutPage";
import { ComparePage } from "./pages/ComparePage";
import { ConnectMcpPage } from "./pages/ConnectMcpPage";
import { GeniePage } from "./pages/GeniePage";
import { HomePage } from "./pages/HomePage";
import { OrderDetailPage, OrdersPage } from "./pages/OrdersPage";
import { GroupInvitePage, GroupOrdersPage } from "./pages/GroupOrdersPage";
import {
  MemoryPage,
  NoticesPage,
  NotFoundPage,
  SavedPage,
  SuggestionsPage,
} from "./pages/OtherScreens";
import { ProfilePage } from "./pages/ProfilePage";
import { RestaurantMenuPage } from "./pages/RestaurantMenuPage";
import { SearchPage } from "./pages/SearchPage";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { profile, profileLoading } = useAppState();
  const location = useLocation();

  if (profileLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FAF8F3] p-6">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-[#1F6B4A] border-t-transparent" />
      </div>
    );
  }

  if (!profile) {
    const next = encodeURIComponent(location.pathname + location.search);
    return <Navigate to={`/login?next=${next}`} replace />;
  }

  return <AppShell>{children}</AppShell>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage defaultTab="login" />} />
      <Route path="/signup" element={<AuthPage defaultTab="signup" />} />
      <Route
        path="/setup"
        element={
          <ProtectedRoute>
            <SetupPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <HomePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/search"
        element={
          <ProtectedRoute>
            <SearchPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/r/:id"
        element={
          <ProtectedRoute>
            <RestaurantMenuPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/genie"
        element={
          <ProtectedRoute>
            <GeniePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/cart"
        element={
          <ProtectedRoute>
            <CartPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/checkout"
        element={
          <ProtectedRoute>
            <CheckoutPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/orders"
        element={
          <ProtectedRoute>
            <OrdersPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/orders/:id"
        element={
          <ProtectedRoute>
            <OrderDetailPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <ProfilePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/memory"
        element={
          <ProtectedRoute>
            <MemoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile/memory"
        element={
          <ProtectedRoute>
            <MemoryPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/connect"
        element={
          <ProtectedRoute>
            <ConnectMcpPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile/connect"
        element={
          <ProtectedRoute>
            <ConnectMcpPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/groups"
        element={
          <ProtectedRoute>
            <GroupOrdersPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/groups/:id"
        element={
          <ProtectedRoute>
            <GroupOrdersPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/g/:invite"
        element={
          <AppShell>
            <GroupInvitePage />
          </AppShell>
        }
      />
      <Route
        path="/compare"
        element={
          <ProtectedRoute>
            <ComparePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/saved"
        element={
          <ProtectedRoute>
            <SavedPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/suggestions"
        element={
          <ProtectedRoute>
            <SuggestionsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/notices"
        element={
          <ProtectedRoute>
            <NoticesPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="*"
        element={
          <ProtectedRoute>
            <NotFoundPage />
          </ProtectedRoute>
        }
      />
    </Routes>
  );
}
