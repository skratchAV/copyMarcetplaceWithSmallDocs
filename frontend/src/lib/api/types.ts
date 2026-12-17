export type OfferType = "sell" | "buy" | "rent_out" | "rent_in" | "exchange" | "give_away";
export type Currency = "MDL" | "EUR" | "USD";
export type PriceType = "fixed" | "negotiable" | "free";
export type ListingAttributeType = "select" | "number" | "text" | "boolean";

export type CategoryNode = {
  id: number;
  slug: string;
  name: string;
  parent_id: number | null;
  children?: CategoryNode[];
};

export type LocationNode = {
  id: number;
  slug: string;
  name: string;
  parent_id: number | null;
  children?: LocationNode[];
};

export type CategoryCrumb = Pick<CategoryNode, "id" | "slug" | "name">;

export type ListingAttribute = {
  id: number;
  slug: string;
  name: string;
  type: ListingAttributeType;
  unit: string | null;
  is_required?: boolean;
  is_filterable?: boolean;
  options: { id: number; label: string }[];
};

export type CategoryDetails = {
  id: number;
  slug: string;
  name: string;
  accepts_listings: boolean;
  breadcrumbs: CategoryCrumb[];
  children: CategoryNode[];
  listing_attributes: ListingAttribute[];
};

export type ListingPrice = {
  amount: number | null;
  currency: Currency | null;
  type: PriceType;
};

export type ListingSummary = {
  id: number;
  title: string;
  offer_type: OfferType;
  price: ListingPrice;
  category_id: number;
  location?: LocationNode;
  cover_url: string | null;
  published_at: string | null;
  is_favorite: boolean;
  author_id: number;
  is_available?: boolean;
};

export type ListingStatus = "draft" | "moderation" | "active" | "rejected" | "expired" | "sold";

/** Объявление в личном кабинете автора. */
export type OwnListing = ListingSummary & {
  status: ListingStatus;
  is_visible_in_catalog: boolean;
  views_count: number;
  expires_at: string | null;
};

export type ListingAttributeValue = {
  slug: string;
  name: string;
  type: ListingAttributeType;
  unit: string | null;
  option_id: number | null;
  value: string | number | boolean | null;
};

export type Listing = {
  id: number;
  title: string;
  description: string;
  offer_type: OfferType;
  status: string;
  price: ListingPrice;
  category?: CategoryNode;
  location?: LocationNode;
  author?: { id: number; name: string; member_since: string | null };
  images: { id: number; url: string }[];
  attributes: ListingAttributeValue[];
  views_count: number;
  is_favorite: boolean;
  published_at: string | null;
  expires_at: string | null;
};

export type Paginated<T> = {
  data: T[];
  meta: { current_page: number; last_page: number; total: number };
};

export type CurrentUser = {
  id: number;
  name: string;
  email: string;
  phone: string;
  locale: string;
  role: string;
  member_since: string | null;
  unread_messages_count: number;
};

export type FormState = { errors: Record<string, string[]>; values?: Record<string, string> };

export type ChatMessage = {
  id: number;
  body: string;
  created_at: string;
  is_mine: boolean;
};

export type ConversationSummary = {
  id: number;
  role: "buyer" | "seller";
  listing: { id: number; title: string; cover_url: string | null; is_deleted: boolean };
  counterpart: { id: number; name: string };
  last_message: { body: string; created_at: string; is_mine: boolean } | null;
  unread_count: number;
  can_reply: boolean;
};

export type ConversationDetails = ConversationSummary & { messages: ChatMessage[] };
