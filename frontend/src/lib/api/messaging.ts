import { requestApi } from "./client";
import type { ConversationDetails, ConversationSummary, Paginated } from "./types";

export function getConversations(token: string, page: number): Promise<Paginated<ConversationSummary>> {
  return requestApi<Paginated<ConversationSummary>>("/conversations", {
    token,
    query: new URLSearchParams({ page: String(page) }),
  });
}

export async function getConversation(token: string, id: string): Promise<ConversationDetails> {
  const { data } = await requestApi<{ data: ConversationDetails }>(`/conversations/${encodeURIComponent(id)}`, { token });
  return data;
}
