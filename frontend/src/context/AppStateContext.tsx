import React, { createContext, useContext, useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiRequest, ApiClientError } from "../lib/api";
import type { CartOut, ProfileOut } from "../lib/types";

export interface CartConflictState {
  dishId: string;
  dishName: string;
  quantity: number;
  mode: "add" | "set";
  currentRestaurantName: string;
  incomingRestaurantName: string;
}

interface AppContextValue {
  profile: ProfileOut | null;
  profileLoading: boolean;
  profileError: Error | null;
  cart: CartOut | null;
  cartLoading: boolean;
  isOnline: boolean;
  announcement: string;
  announce: (msg: string) => void;
  conflict: CartConflictState | null;
  clearConflict: () => void;
  addToCart: (opts: {
    dishId: string;
    dishName: string;
    quantity: number;
    mode?: "add" | "set";
    replace?: boolean;
  }) => Promise<CartOut | null>;
  addMutating: boolean;
  compareIds: string[];
  toggleCompareId: (id: string) => void;
  toast: { type: "ok" | "error"; message: string } | null;
  showToast: (type: "ok" | "error", message: string) => void;
  dismissToast: () => void;
}

const AppStateContext = createContext<AppContextValue | null>(null);

export function AppStateProvider({ children }: { children: React.ReactNode }) {
  const qc = useQueryClient();
  const [isOnline, setIsOnline] = useState(
    typeof navigator !== "undefined" ? navigator.onLine : true
  );
  const [announcement, setAnnouncement] = useState("");
  const [conflict, setConflict] = useState<CartConflictState | null>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [toast, setToast] = useState<{ type: "ok" | "error"; message: string } | null>(null);

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener("online", onOnline);
    window.addEventListener("offline", onOffline);
    return () => {
      window.removeEventListener("online", onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, []);

  const showToast = (type: "ok" | "error", message: string) => {
    setToast({ type, message });
    setAnnouncement(message);
  };

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 4200);
    return () => clearTimeout(t);
  }, [toast]);

  const profileQuery = useQuery({
    queryKey: ["me"],
    queryFn: () => apiRequest<ProfileOut>("/api/me", { skipAuthRedirect: true }),
    retry: false,
    staleTime: 30_000,
  });

  const isAuthed = Boolean(profileQuery.data);

  const cartQuery = useQuery({
    queryKey: ["cart"],
    queryFn: () => apiRequest<CartOut>("/api/cart"),
    enabled: isAuthed,
    staleTime: 10_000,
  });

  const cartMutation = useMutation({
    mutationFn: async (vars: {
      dish_id: string;
      quantity: number;
      mode: "add" | "set";
      replace: boolean;
    }) =>
      apiRequest<CartOut>("/api/cart/items", {
        method: "POST",
        body: JSON.stringify(vars),
      }),
    onSuccess: (updated) => {
      qc.setQueryData(["cart"], updated);
      qc.invalidateQueries({ queryKey: ["cart"] });
    },
  });

  const addToCart = async ({
    dishId,
    dishName,
    quantity,
    mode = "add",
    replace = false,
  }: {
    dishId: string;
    dishName: string;
    quantity: number;
    mode?: "add" | "set";
    replace?: boolean;
  }): Promise<CartOut | null> => {
    try {
      const updated = await cartMutation.mutateAsync({
        dish_id: dishId,
        quantity,
        mode,
        replace,
      });
      setConflict(null);
      if (mode === "set" && quantity === 0) {
        showToast("ok", `Removed ${dishName} from cart`);
      } else {
        showToast("ok", `Cart updated: ${updated.item_count} item(s) • ₹${updated.total}`);
      }
      return updated;
    } catch (err) {
      if (err instanceof ApiClientError && err.code === "CART_CONFLICT") {
        const curName = String(
          (err.details?.current_restaurant as { name?: string } | undefined)?.name ||
            "your current restaurant"
        );
        const incName = String(
          (err.details?.incoming_restaurant as { name?: string } | undefined)?.name ||
            "the new restaurant"
        );
        setConflict({
          dishId,
          dishName,
          quantity,
          mode,
          currentRestaurantName: curName,
          incomingRestaurantName: incName,
        });
        return null;
      }
      const msg = err instanceof Error ? err.message : "Could not update cart";
      showToast("error", msg);
      return null;
    }
  };

  const toggleCompareId = (id: string) => {
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id);
      if (prev.length >= 3) {
        showToast("error", "You can compare up to 3 restaurants at a time.");
        return prev;
      }
      return [...prev, id];
    });
  };

  return (
    <AppStateContext.Provider
      value={{
        profile: profileQuery.data ?? null,
        profileLoading: profileQuery.isLoading,
        profileError: (profileQuery.error as Error) ?? null,
        cart: cartQuery.data ?? null,
        cartLoading: cartQuery.isLoading,
        isOnline,
        announcement,
        announce: setAnnouncement,
        conflict,
        clearConflict: () => setConflict(null),
        addToCart,
        addMutating: cartMutation.isPending,
        compareIds,
        toggleCompareId,
        toast,
        showToast,
        dismissToast: () => setToast(null),
      }}
    >
      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {announcement}
      </div>
      {children}
    </AppStateContext.Provider>
  );
}

export function useAppState(): AppContextValue {
  const ctx = useContext(AppStateContext);
  if (!ctx) throw new Error("useAppState must be used inside AppStateProvider");
  return ctx;
}
