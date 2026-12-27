export type DietType = "veg" | "jain" | "eggetarian" | "nonveg";
export type AllergenType =
  | "dairy"
  | "gluten"
  | "peanut"
  | "tree_nut"
  | "soy"
  | "egg"
  | "shellfish";

export const SUPPORTED_CITIES = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Chennai",
  "Pune",
] as const;

export const ALL_ALLERGENS: readonly AllergenType[] = [
  "dairy",
  "gluten",
  "peanut",
  "tree_nut",
  "soy",
  "egg",
  "shellfish",
] as const;

export interface ApiErrorPayload {
  code: string;
  message: string;
  field?: string | null;
  suggestion?: string | null;
  request_id?: string;
  details?: Record<string, unknown>;
}

export interface ProfileOut {
  user_id: string;
  email: string | null;
  is_eval: boolean;
  diet: DietType;
  allergens: AllergenType[];
  city: string;
  lat: number;
  lng: number;
  budget: number;
  default_address_id: string | null;
  require_app_approval: boolean;
  timezone: string;
  eta_basis: string;
  preview_revoked?: boolean;
}

export interface AddressOut {
  id: string;
  label: string;
  address_text: string;
  city: string;
  lat: number;
  lng: number;
  is_default: boolean;
  created_at: string;
  preview_revoked?: boolean;
}

export interface TokenCreatedResponse {
  id: string;
  label: string;
  prefix: string;
  expires_at: string;
  token_once: string;
}

export interface TokenListItem {
  id: string;
  label: string;
  prefix: string;
  created_at: string;
  expires_at: string;
  revoked_at: string | null;
  last_used_at: string | null;
  active: boolean;
}

export interface RestaurantOut {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  lat: number;
  lng: number;
  rating: number | null;
  open_hours: string;
  is_open: boolean;
  price_band: number;
  eta_minutes: number | null;
  eta_basis: string | null;
  hours_warning: string | null;
}

export interface ComparedRestaurantOut {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  rating: number | null;
  eta_minutes: number;
  eta_basis: string;
  price_band: number;
  open_hours: string;
  is_open: boolean;
  eligible_dish_count: number;
}

export interface DishOut {
  id: string;
  restaurant_id: string;
  restaurant_name: string | null;
  concept_id: string;
  name: string;
  variant_label: string;
  veg_type: "veg" | "egg" | "nonveg";
  jain_friendly: boolean;
  spice_level: number;
  allergens: string[];
  price: number;
  prep_minutes: number;
  rating: number | null;
  is_available: boolean;
  image_url: string;
  image_alt: string;
  eta_minutes: number | null;
  allowed: boolean;
  blocked_reasons: string[];
  matched_by: string[];
}

export interface MenuResponse {
  restaurant: RestaurantOut;
  eta_basis: string;
  hours_warning: string | null;
  dishes: DishOut[];
}

export interface SearchResponse {
  results: DishOut[];
  total: number;
  eta_basis: string;
  concepts_matched: string[];
  empty_reason: string | null;
  relaxable_soft_filters: string[];
  fallback_step: string | null;
  alternatives: DishOut[];
  warnings: string[];
}

export interface CartRestaurantOut {
  id: string;
  name: string;
  city: string;
  cuisine: string;
  is_open: boolean;
  open_hours: string;
  hours_warning: string | null;
  eta_minutes: number;
  eta_basis: string;
}

export interface CartItemOut {
  dish_id: string;
  name: string;
  variant_label: string;
  concept_id: string;
  unit_price: number;
  quantity: number;
  line_total: number;
  veg_type: "veg" | "egg" | "nonveg";
  jain_friendly: boolean;
  allergens: string[];
  is_available: boolean;
  image_url: string;
  image_alt: string;
  eligible: boolean;
  blocked_reasons: string[];
}

export interface CartOut {
  cart_id: string;
  restaurant: CartRestaurantOut | null;
  version: number;
  items: CartItemOut[];
  subtotal: number;
  total: number;
  item_count: number;
  budget: number;
  over_budget: boolean;
  order_exclude_allergens: string[];
  order_diet_override: string | null;
  warnings: string[];
}

export interface OrderPreviewResponse {
  valid: boolean;
  confirmation_id: string;
  expires_at: string;
  cart_version: number;
  snapshot_hash: string;
  restaurant: CartRestaurantOut;
  items: CartItemOut[];
  subtotal: number;
  total: number;
  eta_minutes: number;
  eta_basis: string;
  address_summary: {
    id?: string;
    label?: string;
    address_text?: string;
    city?: string;
    eta_basis?: string;
  };
  diet_allergen_summary: {
    effective_diet: string;
    profile_allergens: string[];
    order_exclude_allergens: string[];
  };
  cross_contact_warning: string;
  requires_ack: string[];
  warnings: string[];
}

export type OrderStatus =
  | "PLACED"
  | "ACCEPTED"
  | "PREPARING"
  | "OUT_FOR_DELIVERY"
  | "DELIVERED"
  | "CANCELLED";

export interface OrderItemOut {
  dish_id: string;
  dish_name: string;
  concept_id: string;
  unit_price: number;
  quantity: number;
  line_total: number;
  veg_type: string;
  allergens: string[];
  participant_name: string | null;
}

export interface OrderEventOut {
  status: OrderStatus;
  occurred_at: string;
  note: string;
}

export interface OrderOut {
  order_id: string;
  order_number: string;
  status: OrderStatus;
  awaiting_app_approval: boolean;
  restaurant_id: string;
  restaurant_name: string;
  subtotal: number;
  total: number;
  eta_minutes: number;
  eta_basis: string;
  address_snapshot: Record<string, unknown>;
  items: OrderItemOut[];
  events: OrderEventOut[];
  placed_at: string;
  cancelled_at: string | null;
  cancel_reason: string | null;
  simulated: boolean;
}

export interface ChatMessageOut {
  id: string;
  role: "user" | "assistant";
  content: string;
  client_message_id: string | null;
  trace_events: Array<{ event: string; data: Record<string, unknown> }>;
  cards: Array<Record<string, unknown>>;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface ConversationStateOut {
  conversation_id: string;
  messages: ChatMessageOut[];
  pending_confirmation_id: string | null;
  last_shown_dish_ids: Array<Record<string, unknown>>;
  active_constraints: Record<string, unknown>;
}

export interface MemoryDishStatusOut {
  dish_id: string;
  dish_name: string;
  concept_id: string;
  quantity: number;
  recorded_unit_price: number;
  current_unit_price: number | null;
  price_changed: boolean;
  eligible: boolean;
  blocked_reasons: string[];
  image_url: string;
  image_alt: string;
}

export interface MemoryItemOut {
  id: string;
  kind: string;
  memory_key: string;
  summary: string;
  restaurant_id: string;
  restaurant_name: string;
  restaurant_is_open: boolean;
  sample_count: number;
  source_order_ids: string[];
  source_order_numbers: string[];
  items: MemoryDishStatusOut[];
  eligible_all: boolean;
  blocked_summary: string | null;
  price_changed: boolean;
  total_current_price: number;
  updated_at: string;
}

export interface MemoryListOut {
  memories: MemoryItemOut[];
  total_completed_orders: number;
  min_orders_required: number;
}

export interface GroupParticipantOut {
  id: string;
  display_name: string;
  diet: DietType;
  allergens: AllergenType[];
  role: "owner" | "guest";
  status: "ACTIVE" | "REMOVED";
  subtotal: number;
  budget_status: string | null;
  joined_at: string;
}

export interface GroupItemOut {
  id: string;
  participant_id: string;
  participant_name: string;
  dish_id: string;
  dish_name: string;
  concept_id: string;
  unit_price: number;
  quantity: number;
  line_total: number;
  veg_type: string;
  jain_friendly: boolean;
  allergens: string[];
  image_url: string;
  image_alt: string;
  eligible: boolean;
  blocked_reasons: string[];
}

export interface GroupStateOut {
  id: string;
  title: string;
  status: string;
  version: number;
  restaurant: CartRestaurantOut | null;
  expires_at: string;
  per_person_budget: number | null;
  budget_split_note: string;
  subtotal: number;
  total: number;
  active_confirmation_id: string | null;
  placed_order_id: string | null;
  my_participant_id: string;
  my_role: "owner" | "guest";
  participants: GroupParticipantOut[];
  items: GroupItemOut[];
  warnings: string[];
}

export interface CreateGroupResponse {
  group: GroupStateOut;
  invite_token: string;
  invite_path: string;
}

export interface JoinGroupResponse {
  group: GroupStateOut;
  participant_token: string;
}

export interface GroupListItemOut {
  id: string;
  title: string;
  status: string;
  restaurant_name: string | null;
  participant_count: number;
  total: number;
  expires_at: string;
  my_role: "owner" | "guest";
}

export interface WeatherSnapshotOut {
  city: string;
  provider: string;
  attribution_url: string;
  condition: string;
  temp_c: number;
  is_raining: boolean;
  weather_code: number | null;
  fetched_at: string;
}

export interface SuggestionDishOut {
  dish: DishOut;
  why_suggested: string;
}

export interface SuggestionsResponse {
  meal_period: "breakfast" | "lunch" | "snacks" | "dinner";
  meal_period_label: string;
  ist_time: string;
  city: string;
  weather_opted_out: boolean;
  weather: WeatherSnapshotOut | null;
  weather_unavailable_reason: string | null;
  suggestions: SuggestionDishOut[];
  disclaimer: string;
}

export interface FavouriteDishOut {
  favourite_id: string;
  created_at: string;
  dish: DishOut;
}

export interface FavouriteRestaurantOut {
  favourite_id: string;
  created_at: string;
  restaurant: RestaurantOut;
}

export interface FavouritesListOut {
  dishes: FavouriteDishOut[];
  restaurants: FavouriteRestaurantOut[];
}

export interface RecentSearchOut {
  id: string;
  query_text: string;
  city: string | null;
  searched_at: string;
}

export interface SavedMealDishStatusOut {
  dish_id: string;
  dish_name: string;
  quantity: number;
  current_unit_price: number | null;
  eligible: boolean;
  blocked_reasons: string[];
  image_url: string;
  image_alt: string;
}

export interface SavedMealOut {
  id: string;
  name: string;
  restaurant_id: string;
  restaurant_name: string;
  restaurant_is_open: boolean;
  items: SavedMealDishStatusOut[];
  eligible_all: boolean;
  blocked_summary: string | null;
  total_current_price: number;
  updated_at: string;
}

export interface NoticeOut {
  notice_key: string;
  kind: "order" | "group";
  title: string;
  body: string;
  link_path: string;
  occurred_at: string;
  dismissed: boolean;
}

export interface NoticesListOut {
  notices: NoticeOut[];
  unread_count: number;
}
