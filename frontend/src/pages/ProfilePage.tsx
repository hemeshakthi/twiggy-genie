import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LogOut, MapPin, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError, setCsrfToken } from "../lib/api";
import { formatAllergenLabel, formatInr } from "../lib/format";
import {
  ALL_ALLERGENS,
  SUPPORTED_CITIES,
  type AddressOut,
  type AllergenType,
  type DietType,
  type ProfileOut,
} from "../lib/types";

const DIETS: Array<{ value: DietType; label: string }> = [
  { value: "veg", label: "Vegetarian" },
  { value: "jain", label: "Jain" },
  { value: "eggetarian", label: "Eggetarian" },
  { value: "nonveg", label: "Non-Vegetarian" },
];

export function ProfilePage() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const { profile, showToast } = useAppState();

  const [diet, setDiet] = useState<DietType>("veg");
  const [allergens, setAllergens] = useState<AllergenType[]>([]);
  const [city, setCity] = useState("Bengaluru");
  const [budget, setBudget] = useState(500);
  const [requireAppApproval, setRequireAppApproval] = useState(false);

  const [addrLabel, setAddrLabel] = useState("");
  const [addrText, setAddrText] = useState("");
  const [addrCity, setAddrCity] = useState("Bengaluru");
  const [addrDefault, setAddrDefault] = useState(true);

  useEffect(() => {
    if (!profile) return;
    setDiet(profile.diet);
    setAllergens(profile.allergens);
    setCity(profile.city);
    setBudget(profile.budget);
    setRequireAppApproval(profile.require_app_approval);
    setAddrCity(profile.city);
  }, [profile]);

  const addrQuery = useQuery({
    queryKey: ["addresses"],
    queryFn: () => apiRequest<AddressOut[]>("/api/addresses"),
  });

  const saveProfileMut = useMutation({
    mutationFn: () =>
      apiRequest<ProfileOut>("/api/me", {
        method: "PATCH",
        body: JSON.stringify({
          diet,
          allergens,
          city,
          budget: Number(budget),
          require_app_approval: requireAppApproval,
        }),
      }),
    onSuccess: async (updated) => {
      qc.setQueryData(["me"], updated);
      await qc.invalidateQueries({ queryKey: ["cart"] });
      showToast(
        "ok",
        updated.preview_revoked
          ? "Profile updated & active order preview revoked for safety."
          : "Profile updated."
      );
    },
    onError: (err) => {
      showToast("error", err instanceof ApiClientError ? err.message : "Save failed");
    },
  });

  const addAddressMut = useMutation({
    mutationFn: () =>
      apiRequest<AddressOut>("/api/addresses", {
        method: "POST",
        body: JSON.stringify({
          label: addrLabel.trim(),
          address_text: addrText.trim(),
          city: addrCity,
          is_default: addrDefault,
        }),
      }),
    onSuccess: async (created) => {
      setAddrLabel("");
      setAddrText("");
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["addresses"] }),
        qc.invalidateQueries({ queryKey: ["me"] }),
        qc.invalidateQueries({ queryKey: ["cart"] }),
      ]);
      showToast(
        "ok",
        created.preview_revoked
          ? "Address saved & active preview revoked."
          : "Address saved."
      );
    },
    onError: (err) => {
      showToast("error", err instanceof ApiClientError ? err.message : "Address save failed");
    },
  });

  const deleteAddrMut = useMutation({
    mutationFn: (id: string) =>
      apiRequest<{ ok: boolean; preview_revoked?: boolean }>(`/api/addresses/${id}`, {
        method: "DELETE",
      }),
    onSuccess: async () => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: ["addresses"] }),
        qc.invalidateQueries({ queryKey: ["me"] }),
      ]);
      showToast("ok", "Address deleted");
    },
  });

  const setDefaultAddrMut = useMutation({
    mutationFn: (id: string) =>
      apiRequest<ProfileOut>("/api/me", {
        method: "PATCH",
        body: JSON.stringify({ default_address_id: id }),
      }),
    onSuccess: async (updated) => {
      qc.setQueryData(["me"], updated);
      await qc.invalidateQueries({ queryKey: ["addresses"] });
      showToast("ok", "Default delivery address updated");
    },
  });

  async function handleLogout() {
    try {
      await apiRequest("/api/logout", { method: "POST" });
    } finally {
      setCsrfToken(null);
      qc.clear();
      navigate("/login");
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#17211C]">
            Profile & Dietary Safety
          </h1>
          <p className="text-sm text-[#56635C]">
            {profile?.email || "Authenticated user"} • Hard dietary & allergen guardrails
            enforced server-side.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void handleLogout()}
          className="inline-flex min-h-[42px] items-center gap-1.5 rounded-xl border border-[#A8322A]/40 px-4 text-xs font-semibold text-[#A8322A] hover:bg-[#FDF1F0]"
        >
          <LogOut className="h-4 w-4" />
          Sign Out
        </button>
      </div>

      {/* Preferences */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          saveProfileMut.mutate();
        }}
        className="space-y-5 rounded-2xl border border-[#D7DDD9] bg-white p-5 sm:p-6"
      >
        <h2 className="text-lg font-bold text-[#17211C]">Dietary & Budget Guardrails</h2>

        <div>
          <span className="block text-xs font-bold uppercase tracking-wider text-[#56635C]">
            Diet
          </span>
          <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
            {DIETS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => setDiet(opt.value)}
                className={`min-h-[42px] rounded-xl border px-3 text-xs font-bold transition ${
                  diet === opt.value
                    ? "border-[#1F6B4A] bg-[#EEF7F2] text-[#1F6B4A]"
                    : "border-[#D7DDD9] text-[#56635C] hover:border-[#1F6B4A]"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div>
          <span className="block text-xs font-bold uppercase tracking-wider text-[#56635C]">
            Allergens to Exclude Strictly
          </span>
          <div className="mt-2 flex flex-wrap gap-2">
            {ALL_ALLERGENS.map((alg) => {
              const active = allergens.includes(alg);
              return (
                <button
                  key={alg}
                  type="button"
                  onClick={() =>
                    setAllergens((prev) =>
                      prev.includes(alg) ? prev.filter((a) => a !== alg) : [...prev, alg]
                    )
                  }
                  className={`min-h-[38px] rounded-full border px-3 text-xs font-semibold transition ${
                    active
                      ? "border-[#A8322A] bg-[#FDF1F0] text-[#A8322A]"
                      : "border-[#D7DDD9] bg-[#FAF8F3] text-[#17211C]"
                  }`}
                >
                  {active ? "Exclude: " : ""}
                  {formatAllergenLabel(alg)}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block text-xs font-bold text-[#17211C]">
            Default City
            <select
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="mt-1.5 h-11 w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm"
            >
              {SUPPORTED_CITIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-xs font-bold text-[#17211C]">
            Default Order Budget ({formatInr(budget)})
            <input
              type="number"
              min={50}
              max={10000}
              step={50}
              value={budget}
              onChange={(e) => setBudget(Number(e.target.value) || 50)}
              className="mt-1.5 h-11 w-full rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm tabular-nums"
            />
          </label>
        </div>

        <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] p-3.5 text-sm">
          <input
            type="checkbox"
            checked={requireAppApproval}
            onChange={(e) => setRequireAppApproval(e.target.checked)}
            className="mt-1 h-4 w-4 accent-[#1F6B4A]"
          />
          <div>
            <span className="flex items-center gap-1.5 font-bold text-[#17211C]">
              <ShieldCheck className="h-4 w-4 text-[#1F6B4A]" />
              Require in-app final approval (AP1)
            </span>
            <p className="text-xs text-[#56635C]">
              Hold confirmed orders in <code>awaiting_app_approval</code> until you approve
              inside Twiggy.
            </p>
          </div>
        </label>

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saveProfileMut.isPending}
            className="min-h-[44px] rounded-xl bg-[#1F6B4A] px-5 text-sm font-semibold text-white hover:bg-[#18543A] disabled:opacity-50"
          >
            {saveProfileMut.isPending ? "Saving..." : "Save Profile"}
          </button>
        </div>
      </form>

      {/* Saved Addresses */}
      <section className="rounded-2xl border border-[#D7DDD9] bg-white p-5 sm:p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-lg font-bold text-[#17211C]">
            <MapPin className="h-5 w-5 text-[#1F6B4A]" />
            Saved Delivery Addresses
          </h2>
          <span className="text-xs text-[#56635C]">
            Fallback: {profile?.eta_basis || "city_center"}
          </span>
        </div>

        <ul className="space-y-2">
          {(addrQuery.data || []).map((addr) => (
            <li
              key={addr.id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-4 py-3 text-sm"
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-[#17211C]">{addr.label}</span>
                  <span className="text-xs text-[#56635C]">({addr.city})</span>
                  {addr.is_default && (
                    <span className="rounded-full bg-[#EEF7F2] px-2 py-0.5 text-[11px] font-bold text-[#1F6B4A]">
                      Default
                    </span>
                  )}
                </div>
                <p className="text-xs text-[#56635C]">{addr.address_text}</p>
              </div>
              <div className="flex items-center gap-2">
                {!addr.is_default && (
                  <button
                    type="button"
                    onClick={() => setDefaultAddrMut.mutate(addr.id)}
                    className="min-h-[36px] rounded-lg border border-[#1F6B4A] px-3 text-xs font-semibold text-[#1F6B4A] hover:bg-[#EEF7F2]"
                  >
                    Set Default
                  </button>
                )}
                <button
                  type="button"
                  aria-label={`Delete address ${addr.label}`}
                  onClick={() => deleteAddrMut.mutate(addr.id)}
                  className="flex h-9 w-9 items-center justify-center rounded-lg border border-[#D7DDD9] text-[#A8322A] hover:bg-[#FDF1F0]"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </li>
          ))}
          {(addrQuery.data || []).length === 0 && (
            <li className="rounded-xl border border-dashed border-[#D7DDD9] p-4 text-xs text-[#56635C]">
              No saved addresses yet — using {profile?.city} city-centre ETA fallback.
            </li>
          )}
        </ul>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            addAddressMut.mutate();
          }}
          className="grid gap-3 border-t border-[#F1EFE8] pt-4 sm:grid-cols-3"
        >
          <input
            type="text"
            required
            aria-label="Address label"
            placeholder="Label (e.g. Home)"
            value={addrLabel}
            onChange={(e) => setAddrLabel(e.target.value)}
            className="h-11 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm"
          />
          <input
            type="text"
            required
            aria-label="Street or locality"
            placeholder="Street / Locality"
            value={addrText}
            onChange={(e) => setAddrText(e.target.value)}
            className="h-11 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm sm:col-span-2"
          />
          <select
            aria-label="Address city"
            value={addrCity}
            onChange={(e) => setAddrCity(e.target.value)}
            className="h-11 rounded-xl border border-[#D7DDD9] bg-[#FAF8F3] px-3 text-sm"
          >
            {SUPPORTED_CITIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <label className="flex items-center gap-2 text-xs font-medium text-[#17211C]">
            <input
              type="checkbox"
              checked={addrDefault}
              onChange={(e) => setAddrDefault(e.target.checked)}
              className="h-4 w-4 accent-[#1F6B4A]"
            />
            Make default address
          </label>
          <button
            type="submit"
            disabled={addAddressMut.isPending}
            className="inline-flex h-11 items-center justify-center gap-1.5 rounded-xl bg-[#1F6B4A] px-4 text-xs font-semibold text-white hover:bg-[#18543A]"
          >
            <Plus className="h-4 w-4" />
            Add Address
          </button>
        </form>
      </section>

      {/* Quick links to secondary screens */}
      <section className="grid gap-3 sm:grid-cols-4">
        <Link
          to="/connect"
          className="rounded-xl border border-[#D7DDD9] bg-white p-4 text-sm font-bold text-[#17211C] hover:border-[#1F6B4A]"
        >
          Connect AI Assistant (MCP) →
        </Link>
        <Link
          to="/suggestions"
          className="rounded-xl border border-[#D7DDD9] bg-white p-4 text-sm font-bold text-[#17211C] hover:border-[#1F6B4A]"
        >
          Meal Suggestions →
        </Link>
        <Link
          to="/memory"
          className="rounded-xl border border-[#D7DDD9] bg-white p-4 text-sm font-bold text-[#17211C] hover:border-[#1F6B4A]"
        >
          Genie Memory →
        </Link>
        <Link
          to="/notices"
          className="rounded-xl border border-[#D7DDD9] bg-white p-4 text-sm font-bold text-[#17211C] hover:border-[#1F6B4A]"
        >
          Notices & Disclosures →
        </Link>
      </section>
    </div>
  );
}
