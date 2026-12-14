/** Where to go after signing in: the ?next= path if it is a safe local path. */
export function getPostLoginPath(): string {
  const next = new URLSearchParams(window.location.search).get("next");
  return next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard";
}
