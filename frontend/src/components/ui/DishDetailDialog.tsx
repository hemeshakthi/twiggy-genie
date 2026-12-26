import * as Dialog from "@radix-ui/react-dialog";
import { AlertTriangle, Clock, Star, X } from "lucide-react";
import { useState } from "react";
import { useAppState } from "../../context/AppStateContext";
import { formatInr, formatRating } from "../../lib/format";
import type { DishOut } from "../../lib/types";
import { AllergenPills, DietBadge, DishImage, SpiceMeter } from "./Primitives";

export function DishDetailDialog({
  dish,
  siblings = [],
  onClose,
}: {
  dish: DishOut | null;
  siblings?: DishOut[];
  onClose: () => void;
}) {
  const { addToCart, addMutating, isOnline } = useAppState();
  const [selected, setSelected] = useState<DishOut | null>(null);
  const [qty, setQty] = useState(1);

  const active = selected && selected.concept_id === dish?.concept_id ? selected : dish;
  const variants =
    active && siblings.length > 0
      ? siblings.filter(
          (s) => s.concept_id === active.concept_id && s.restaurant_id === active.restaurant_id
        )
      : [];

  return (
    <Dialog.Root
      open={Boolean(dish)}
      onOpenChange={(open) => {
        if (!open) {
          setSelected(null);
          setQty(1);
          onClose();
        }
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/50 backdrop-blur-[1px]" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 max-h-[90vh] w-[94vw] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-2xl border border-[#D7DDD9] bg-white p-5 shadow-xl">
          {active && (
            <>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <DietBadge vegType={active.veg_type} jainFriendly={active.jain_friendly} />
                  <Dialog.Title className="mt-2 text-xl font-extrabold text-[#17211C]">
                    {active.name}
                  </Dialog.Title>
                  {active.restaurant_name && (
                    <p className="text-xs font-medium text-[#56635C]">{active.restaurant_name}</p>
                  )}
                </div>
                <button
                  type="button"
                  onClick={onClose}
                  aria-label="Close dish details"
                  className="rounded-lg p-2 text-[#56635C] hover:bg-[#F1EFE8]"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>

              <div className="mt-3">
                <DishImage src={active.image_url} alt={active.image_alt} dishName={active.name} />
                <p className="mt-1.5 text-[11px] text-[#56635C]">
                  Illustrative photo — not restaurant plating or allergen proof.
                </p>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-4 text-sm text-[#56635C] tabular-nums">
                <span className="text-lg font-extrabold text-[#17211C]">
                  {formatInr(active.price)}
                </span>
                <span className="inline-flex items-center gap-1 font-semibold text-[#17211C]">
                  <Star className="h-4 w-4 fill-[#F2B441] text-[#F2B441]" />
                  {formatRating(active.rating)}
                </span>
                <SpiceMeter level={active.spice_level} />
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-4 w-4" /> Prep {active.prep_minutes} min
                </span>
              </div>

              <div className="mt-3">
                <AllergenPills allergens={active.allergens} />
              </div>

              {variants.length > 1 && (
                <div className="mt-4">
                  <p className="text-xs font-bold uppercase tracking-wider text-[#56635C]">
                    Available Variants
                  </p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {variants.map((v) => (
                      <button
                        key={v.id}
                        type="button"
                        onClick={() => setSelected(v)}
                        className={`min-h-[38px] rounded-lg border px-3 text-xs font-semibold tabular-nums ${
                          v.id === active.id
                            ? "border-[#1F6B4A] bg-[#EEF7F2] text-[#1F6B4A]"
                            : "border-[#D7DDD9] bg-white text-[#17211C] hover:border-[#1F6B4A]"
                        }`}
                      >
                        {v.variant_label} • {formatInr(v.price)}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div className="mt-4 rounded-xl bg-[#FFF1CC] px-3 py-2.5 text-xs text-[#6B4A00]">
                <div className="flex items-start gap-2">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>
                    Catalogue allergens reflect restaurant declarations. Kitchens may share oil or
                    surfaces; cross-contact cannot be ruled out.
                  </span>
                </div>
              </div>

              {!active.allowed ? (
                <div className="mt-4 rounded-xl border border-[#A8322A]/30 bg-[#FDF1F0] p-3 text-xs text-[#A8322A]">
                  Blocked by policy: {active.blocked_reasons.join(", ")}
                </div>
              ) : (
                <div className="mt-5 flex items-center justify-between gap-3">
                  <div className="inline-flex items-center rounded-lg border border-[#D7DDD9]">
                    <button
                      type="button"
                      onClick={() => setQty((q) => Math.max(1, q - 1))}
                      className="h-11 w-10 text-base font-bold text-[#17211C]"
                      aria-label="Decrease quantity"
                    >
                      −
                    </button>
                    <span className="min-w-8 text-center text-sm font-bold tabular-nums">{qty}</span>
                    <button
                      type="button"
                      onClick={() => setQty((q) => Math.min(50, q + 1))}
                      className="h-11 w-10 text-base font-bold text-[#17211C]"
                      aria-label="Increase quantity"
                    >
                      +
                    </button>
                  </div>

                  <button
                    type="button"
                    disabled={!isOnline || addMutating}
                    onClick={async () => {
                      await addToCart({
                        dishId: active.id,
                        dishName: active.name,
                        quantity: qty,
                        mode: "add",
                      });
                      onClose();
                    }}
                    className="min-h-[44px] flex-1 rounded-lg bg-[#1F6B4A] px-4 text-sm font-semibold text-white hover:bg-[#18543A] disabled:opacity-50 tabular-nums"
                  >
                    Add {qty} • {formatInr(active.price * qty)}
                  </button>
                </div>
              )}
            </>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
