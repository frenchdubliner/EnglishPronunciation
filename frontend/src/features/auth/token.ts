/** Emailed links carry their token as `#token=...`. Call from event handlers only. */
export const tokenFromUrl = () =>
  new URLSearchParams(window.location.hash.slice(1)).get("token") ?? "";
