import React, { useState } from "react";
import * as Tabs from "@radix-ui/react-tabs";
import { useQueryClient } from "@tanstack/react-query";
import { Eye, EyeOff, Lock, ShieldCheck } from "lucide-react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { useAppState } from "../context/AppStateContext";
import { apiRequest, ApiClientError, setCsrfToken } from "../lib/api";
import { formatAllergenLabel } from "../lib/format";
import {
  ALL_ALLERGENS,
  SUPPORTED_CITIES,
  type AllergenType,
  type DietType,
  type ProfileOut,
} from "../lib/types";
import { TwiggyLogo } from "../components/ui/Primitives";

export function AuthPage({ defaultTab }: { defaultTab?: "login" | "signup" }) {
  const [searchParams] = useSearchParams();
  const location = useLocation();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const { isOnline } = useAppState();

  const initialTab =
    defaultTab || (location.pathname.includes("signup") ? "signup" : "login");
  const [tab, setTab] = useState<"login" | "signup">(initialTab);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [diet, setDiet] = useState<DietType>("veg");
  const [allergens, setAllergens] = useState<AllergenType[]>([]);
  const [city, setCity] = useState<string>("Bengaluru");
  const [budget, setBudget] = useState<string>("600");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const nextUrl = searchParams.get("next") || "/";

  const toggleAllergen = (alg: AllergenType) => {
    setAllergens((prev) =>
      prev.includes(alg) ? prev.filter((x) => x !== alg) : [...prev, alg]
    );
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setBusy(true);
    try {
      const res = await apiRequest<{ user: ProfileOut; csrf_token: string }>("/api/login", {
        method: "POST",
        skipAuthRedirect: true,
        body: JSON.stringify({ email: email.trim(), password }),
      });
      setCsrfToken(res.csrf_token);
      qc.setQueryData(["me"], res.user);
      await qc.invalidateQueries({ queryKey: ["cart"] });
      navigate(nextUrl.startsWith("/") ? nextUrl : "/");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not sign in.");
    } finally {
      setBusy(false);
    }
  };

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    const parsedBudget = Number(budget);
    if (!Number.isFinite(parsedBudget) || parsedBudget <= 0) {
      setError("Enter a positive budget in rupees.");
      return;
    }
    setBusy(true);
    try {
      const res = await apiRequest<{ user: ProfileOut; csrf_token: string }>("/api/signup", {
        method: "POST",
        skipAuthRedirect: true,
        body: JSON.stringify({
          email: email.trim(),
          password,
          diet,
          allergens,
          city,
          budget: Math.round(parsedBudget),
        }),
      });
      setCsrfToken(res.csrf_token);
      qc.setQueryData(["me"], res.user);
      await qc.invalidateQueries({ queryKey: ["cart"] });
      navigate(nextUrl !== "/" ? nextUrl : "/setup");
    } catch (err) {
      setError(err instanceof ApiClientError ? err.message : "Could not create account.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-md py-6">
      <div className="mb-6 text-center">
        <TwiggyLogo />
        <p className="mt-2 text-sm text-[#56635C]">
          Real food ordering with strict diet, allergen, and confirmation protection.
        </p>
      </div>

      <div className="rounded-2xl border border-[#D7DDD9] bg-white p-6 shadow-xs">
        <Tabs.Root value={tab} onValueChange={(v) => { setError(null); setTab(v as "login" | "signup"); }}>
          <Tabs.List className="grid grid-cols-2 gap-1 rounded-xl bg-[#F1EFE8] p-1">
            <Tabs.Trigger
              value="login"
              className="min-h-[42px] rounded-lg text-sm font-semibold text-[#56635C] data-[state=active]:bg-white data-[state=active]:text-[#1F6B4A] data-[state=active]:shadow-xs"
            >
              Sign In
            </Tabs.Trigger>
            <Tabs.Trigger
              value="signup"
              className="min-h-[42px] rounded-lg text-sm font-semibold text-[#56635C] data-[state=active]:bg-white data-[state=active]:text-[#1F6B4A] data-[state=active]:shadow-xs"
            >
              Create Account
            </Tabs.Trigger>
          </Tabs.List>

          {error && (
            <div
              role="alert"
              className="mt-4 rounded-xl border border-[#A8322A]/30 bg-[#FDF1F0] px-3 py-2.5 text-sm font-medium text-[#A8322A]"
            >
              {error}
            </div>
          )}

          <Tabs.Content value="login">
            <form onSubmit={handleLogin} className="mt-5 space-y-4">
              <div>
                <label htmlFor="login-email" className="block text-sm font-semibold text-[#17211C]">
                  Email address
                </label>
                <input
                  id="login-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="mt-1.5 h-11 w-full rounded-lg border border-[#6E7872] bg-white px-3 text-base"
                  placeholder="you@example.com"
                />
              </div>

              <div>
                <label htmlFor="login-password" className="block text-sm font-semibold text-[#17211C]">
                  Password
                </label>
                <div className="relative mt-1.5">
                  <input
                    id="login-password"
                    type={showPw ? "text" : "password"}
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="h-11 w-full rounded-lg border border-[#6E7872] bg-white pl-3 pr-11 text-base"
                    placeholder="At least 8 characters"
                  />
                  <button
                    type="button"
                    aria-label={showPw ? "Hide password" : "Show password"}
                    onClick={() => setShowPw((s) => !s)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-2 text-[#56635C]"
                  >
                    {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={busy || !isOnline}
                className="min-h-[44px] w-full rounded-lg bg-[#1F6B4A] font-semibold text-white hover:bg-[#18543A] disabled:opacity-50"
              >
                {busy ? "Signing in..." : "Sign In"}
              </button>
            </form>
          </Tabs.Content>

          <Tabs.Content value="signup">
            <form onSubmit={handleSignup} className="mt-5 space-y-4">
              <div>
                <label htmlFor="su-email" className="block text-sm font-semibold text-[#17211C]">
                  Email address
                </label>
                <input
                  id="su-email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="mt-1.5 h-11 w-full rounded-lg border border-[#6E7872] bg-white px-3 text-base"
                  placeholder="you@example.com"
                />
              </div>

              <div>
                <label htmlFor="su-password" className="block text-sm font-semibold text-[#17211C]">
                  Password (min 8 characters)
                </label>
                <div className="relative mt-1.5">
                  <input
                    id="su-password"
                    type={showPw ? "text" : "password"}
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="h-11 w-full rounded-lg border border-[#6E7872] bg-white pl-3 pr-11 text-base"
                  />
                  <button
                    type="button"
                    aria-label={showPw ? "Hide password" : "Show password"}
                    onClick={() => setShowPw((s) => !s)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-2 text-[#56635C]"
                  >
                    {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="su-city" className="block text-sm font-semibold text-[#17211C]">
                    City
                  </label>
                  <select
                    id="su-city"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="mt-1.5 h-11 w-full rounded-lg border border-[#6E7872] bg-white px-3 text-base"
                  >
                    {SUPPORTED_CITIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="su-budget" className="block text-sm font-semibold text-[#17211C]">
                    Default Budget (₹)
                  </label>
                  <input
                    id="su-budget"
                    type="number"
                    min={50}
                    max={50000}
                    value={budget}
                    onChange={(e) => setBudget(e.target.value)}
                    className="mt-1.5 h-11 w-full rounded-lg border border-[#6E7872] bg-white px-3 text-base tabular-nums"
                  />
                </div>
              </div>

              <div>
                <span className="block text-sm font-semibold text-[#17211C]">Dietary Preference</span>
                <div className="mt-1.5 grid grid-cols-2 gap-2">
                  {(
                    [
                      { id: "veg", label: "Vegetarian" },
                      { id: "jain", label: "Jain (Strict)" },
                      { id: "eggetarian", label: "Eggetarian" },
                      { id: "nonveg", label: "Non-Veg" },
                    ] as const
                  ).map((d) => (
                    <button
                      key={d.id}
                      type="button"
                      onClick={() => setDiet(d.id)}
                      className={`min-h-[42px] rounded-lg border px-3 text-xs font-semibold transition ${
                        diet === d.id
                          ? "border-[#1F6B4A] bg-[#EEF7F2] text-[#1F6B4A]"
                          : "border-[#D7DDD9] text-[#56635C]"
                      }`}
                    >
                      {d.label}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <span className="block text-sm font-semibold text-[#17211C]">
                  Allergens to Lock Out
                </span>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {ALL_ALLERGENS.map((alg) => (
                    <button
                      key={alg}
                      type="button"
                      onClick={() => toggleAllergen(alg)}
                      className={`min-h-[36px] rounded-full border px-3 text-xs font-semibold transition ${
                        allergens.includes(alg)
                          ? "border-[#A8322A] bg-[#FDF1F0] text-[#A8322A]"
                          : "border-[#D7DDD9] bg-[#FAF8F3] text-[#56635C]"
                      }`}
                    >
                      {formatAllergenLabel(alg)}
                    </button>
                  ))}
                </div>
              </div>

              <button
                type="submit"
                disabled={busy || !isOnline}
                className="min-h-[44px] w-full rounded-lg bg-[#1F6B4A] font-semibold text-white hover:bg-[#18543A] disabled:opacity-50"
              >
                {busy ? "Creating account..." : "Create Account"}
              </button>
            </form>
          </Tabs.Content>
        </Tabs.Root>

        <div className="mt-5 flex items-center gap-2 rounded-lg bg-[#F1EFE8] px-3 py-2 text-xs text-[#56635C]">
          <Lock className="h-3.5 w-3.5 shrink-0 text-[#1F6B4A]" />
          <span>Same-origin HttpOnly cookie + CSRF protection enabled.</span>
        </div>
      </div>
    </div>
  );
}

export function SetupPage() {
  const { profile, isOnline, showToast } = useAppState();
  const qc = useQueryClient();
  const navigate = useNavigate();

  const [city, setCity] = useState(profile?.city || "Bengaluru");
  const [diet, setDiet] = useState<DietType>(profile?.diet || "veg");
  const [allergens, setAllergens] = useState<AllergenType[]>(profile?.allergens || []);
  const [budget, setBudget] = useState(String(profile?.budget || 600));
  const [addrText, setAddrText] = useState("");
  const [busy, setBusy] = useState(false);

  const toggleAllergen = (alg: AllergenType) => {
    setAllergens((prev) =>
      prev.includes(alg) ? prev.filter((x) => x !== alg) : [...prev, alg]
    );
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const updated = await apiRequest<ProfileOut>("/api/me", {
        method: "PATCH",
        body: JSON.stringify({
          city,
          diet,
          allergens,
          budget: Math.max(50, Math.round(Number(budget) || 600)),
        }),
      });
      if (addrText.trim()) {
        await apiRequest("/api/addresses", {
          method: "POST",
          body: JSON.stringify({
            label: "Default",
            address_text: addrText.trim(),
            city,
            is_default: true,
          }),
        });
      }
      qc.setQueryData(["me"], updated);
      await qc.invalidateQueries({ queryKey: ["me"] });
      showToast("ok", "Preferences saved.");
      navigate("/");
    } catch (err) {
      showToast("error", err instanceof Error ? err.message : "Could not save preferences.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl rounded-2xl border border-[#D7DDD9] bg-white p-6 shadow-xs">
      <div className="flex items-center gap-2 text-[#1F6B4A]">
        <ShieldCheck className="h-5 w-5" />
        <h1 className="text-xl font-extrabold text-[#17211C]">Confirm Your Food Safety Profile</h1>
      </div>
      <p className="mt-1 text-sm text-[#56635C]">
        Profile diet & allergen rules are strictly enforced across search, cart, Genie chat, and MCP.
      </p>

      <form onSubmit={handleSave} className="mt-5 space-y-5">
        <div>
          <label htmlFor="setup-city" className="block text-sm font-semibold">
            Delivery City (6 supported cities)
          </label>
          <select
            id="setup-city"
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="mt-1.5 h-11 w-full rounded-lg border border-[#6E7872] bg-white px-3 text-base"
          >
            {SUPPORTED_CITIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div>
          <span className="block text-sm font-semibold">Dietary Rule</span>
          <div className="mt-2 grid gap-2 sm:grid-cols-2">
            {(
              [
                { id: "veg", title: "Vegetarian", desc: "Plant-based + dairy; excludes egg & meat" },
                { id: "jain", title: "Jain Strict", desc: "Requires dishes marked jain_friendly=true" },
                { id: "eggetarian", title: "Eggetarian", desc: "Vegetarian dishes plus egg dishes" },
                { id: "nonveg", title: "Non-Vegetarian", desc: "All dishes unless allergen blocked" },
              ] as const
            ).map((d) => (
              <button
                key={d.id}
                type="button"
                onClick={() => setDiet(d.id)}
                className={`rounded-xl border p-3 text-left transition ${
                  diet === d.id
                    ? "border-[#1F6B4A] bg-[#EEF7F2]"
                    : "border-[#D7DDD9] hover:border-[#1F6B4A]/50"
                }`}
              >
                <p className="text-sm font-bold text-[#17211C]">{d.title}</p>
                <p className="mt-0.5 text-xs text-[#56635C]">{d.desc}</p>
              </button>
            ))}
          </div>
        </div>

        <div>
          <span className="block text-sm font-semibold">Locked Allergen Exclusions</span>
          <div className="mt-2 flex flex-wrap gap-2">
            {ALL_ALLERGENS.map((alg) => (
              <button
                key={alg}
                type="button"
                onClick={() => toggleAllergen(alg)}
                className={`min-h-[38px] rounded-full border px-3 text-xs font-semibold ${
                  allergens.includes(alg)
                    ? "border-[#A8322A] bg-[#FDF1F0] text-[#A8322A]"
                    : "border-[#D7DDD9] bg-[#FAF8F3] text-[#56635C]"
                }`}
              >
                {formatAllergenLabel(alg)}
              </button>
            ))}
          </div>
        </div>

        <div className="grid gap-3 sm:grid-cols-2">
          <div>
            <label htmlFor="setup-budget" className="block text-sm font-semibold">
              Order Budget (₹)
            </label>
            <input
              id="setup-budget"
              type="number"
              min={50}
              value={budget}
              onChange={(e) => setBudget(e.target.value)}
              className="mt-1.5 h-11 w-full rounded-lg border border-[#6E7872] px-3 text-base tabular-nums"
            />
          </div>
          <div>
            <label htmlFor="setup-addr" className="block text-sm font-semibold">
              Street Address (optional)
            </label>
            <input
              id="setup-addr"
              type="text"
              value={addrText}
              onChange={(e) => setAddrText(e.target.value)}
              placeholder="Leave blank for city-centre ETA"
              className="mt-1.5 h-11 w-full rounded-lg border border-[#6E7872] px-3 text-base"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={busy || !isOnline}
          className="min-h-[44px] w-full rounded-lg bg-[#1F6B4A] font-semibold text-white hover:bg-[#18543A] disabled:opacity-50"
        >
          {busy ? "Saving..." : "Save & Start Exploring"}
        </button>
      </form>
    </div>
  );
}
