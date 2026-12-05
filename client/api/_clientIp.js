// Files starting with "_" are not served as Vercel functions.
//
// The backend rate-limits per user, but every request it gets comes from this
// proxy. Forward the browser's address so each user gets their own limit.
// Vercel sets x-real-ip and x-forwarded-for itself and overwrites any value the
// browser sent, so neither can be spoofed from outside.
export const CLIENT_IP_HEADER = "X-Client-IP";

// `headers` is a Fetch Headers object (edge runtime) or a plain Node object.
export function clientIpHeaders(headers) {
  const get = (name) =>
    typeof headers?.get === "function" ? headers.get(name) : headers?.[name];
  const ip = (
    get("x-real-ip") || String(get("x-forwarded-for") ?? "").split(",")[0]
  ).trim();
  return ip ? { [CLIENT_IP_HEADER]: ip } : {};
}
